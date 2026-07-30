"""PySide6 参数面板：Channel Box 的另一张脸"""
from PySide6 import QtCore, QtWidgets
from shiboken6 import wrapInstance
import maya.OpenMayaUI as omui
import maya.cmds as cmds

from .. import bake
from ..params import BY_RISER, PARAMS, StairParams, clamp_params, from_slider, to_slider

_panel = None

GROUPS_UI = (
    ("整体", ("stairType", "floorCount", "stepMode", "stepCount", "targetRiser", "totalHeight", "stairWidth", "stepDepth", "treadThickness", "smoothAngle")),
    ("侧梁", ("stringerStyle", "stringerWidth")),
    ("栏杆", ("railSide", "railHeight", "postSpacing", "postWidth", "railRadius")),
    ("转折", ("landingIndex", "turnDirection", "flightGap")),
    ("螺旋", ("centerRadius", "sweepAngle")),
)

_SPECS = {s["attr"]: s for s in PARAMS}


def maya_main_window():
    return wrapInstance(int(omui.MQtUtil.mainWindow()), QtWidgets.QWidget)


def show():
    global _panel
    if _panel is None:
        _panel = StairPanel(parent=maya_main_window())
    _panel.show()
    _panel.raise_()
    _panel.refresh_targets()


class StairPanel(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("楼梯生成器")
        self._jobs = []
        self._widgets = {}       # attr -> 取值控件（SpinBox / ComboBox）
        self._sliders = {}       # attr -> QSlider（enum 参数没有）
        self._updating = False
        self._build_ui()

    # ---------- UI 搭建 ----------
    def _build_ui(self):
        lay = QtWidgets.QVBoxLayout(self)
        top = QtWidgets.QHBoxLayout()
        lay.addLayout(top)
        self.btn_create = QtWidgets.QPushButton("创建楼梯")
        self.combo_target = QtWidgets.QComboBox()
        top.addWidget(self.btn_create)
        top.addWidget(self.combo_target, 1)
        specs = {s["attr"]: s for s in PARAMS}
        for title, attrs in GROUPS_UI:
            box = QtWidgets.QGroupBox(title)
            form = QtWidgets.QFormLayout(box)
            for attr in attrs:
                row, w = self._make_widget(specs[attr])
                self._widgets[attr] = w
                form.addRow(specs[attr]["label"], row)
            lay.addWidget(box)
        self.btn_bake = QtWidgets.QPushButton("烘焙定型")
        lay.addWidget(self.btn_bake)
        self.btn_create.clicked.connect(self._on_create)
        self.btn_bake.clicked.connect(self._on_bake)
        self.combo_target.currentTextChanged.connect(self._on_target_changed)

    def _make_widget(self, spec):
        """返回 (整行控件, 取值控件)。数值参数是「滑杆 + 数值框」，enum 仍是下拉。"""
        attr = spec["attr"]
        if spec["kind"] == "enum":
            w = QtWidgets.QComboBox()
            w.addItems(list(spec["options"]))
            w.currentIndexChanged.connect(lambda v, a=attr: self._to_node(a, v))
            return w, w

        if spec["kind"] == "int":
            box = QtWidgets.QSpinBox()
        else:
            box = QtWidgets.QDoubleSpinBox()
            box.setDecimals(1)
        box.setRange(spec["min"], spec["max"])
        box.valueChanged.connect(lambda v, a=attr, s=spec: self._on_box(a, s, v))

        slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        slider.setRange(to_slider(spec, spec["min"]), to_slider(spec, spec["max"]))
        slider.valueChanged.connect(lambda t, s=spec: self._on_slider(s, t))
        # 一次拖动 = 一步撤销：按下开 chunk、松开关闭，否则拖一下会刷爆 undo 队列
        slider.sliderPressed.connect(
            lambda: cmds.undoInfo(openChunk=True, chunkName="stairSlider"))
        slider.sliderReleased.connect(lambda: cmds.undoInfo(closeChunk=True))
        self._sliders[attr] = slider

        row = QtWidgets.QWidget()
        h = QtWidgets.QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        h.addWidget(slider, 1)
        h.addWidget(box)
        return row, box

    def _on_slider(self, spec, tick):
        """滑杆 -> 数值框；再由数值框写回节点，保证通往节点只有一条路径"""
        if self._updating:
            return
        self._widgets[spec["attr"]].setValue(from_slider(spec, tick))

    def _on_box(self, attr, spec, value):
        self._sync_slider(attr, spec, value)
        self._to_node(attr, value)

    def _sync_slider(self, attr, spec, value):
        """数值框 -> 滑杆；期间置 _updating，防止绕回 _on_slider 形成回环"""
        slider = self._sliders.get(attr)
        if slider is None:
            return
        prev, self._updating = self._updating, True
        try:
            slider.setValue(to_slider(spec, value))
        finally:
            self._updating = prev

    # ---------- 数据流 ----------
    def target(self):
        return self.combo_target.currentText() or None

    def _to_node(self, attr, value):
        node = self.target()
        if self._updating or not node or not cmds.objExists(node):
            return
        cmds.setAttr(node + "." + attr, value)

    def _from_node(self):
        node = self.target()
        if not node or not cmds.objExists(node):
            return
        self._updating = True
        try:
            for attr, w in self._widgets.items():
                v = cmds.getAttr(node + "." + attr)
                if isinstance(w, QtWidgets.QComboBox):
                    w.setCurrentIndex(int(v))
                else:
                    w.setValue(v)
                    slider = self._sliders.get(attr)
                    if slider is not None:
                        slider.setValue(to_slider(_SPECS[attr], v))
            self._apply_step_mode()      # 仍在 _updating 内，置灰与回填不会写回节点
        finally:
            self._updating = False

    def _current_params(self):
        """把节点上的全部属性读成 StairParams，好复用纯 Python 层的推导逻辑"""
        node = self.target()
        return StairParams(**{s["field"]: cmds.getAttr(node + "." + s["attr"])
                              for s in PARAMS})

    def _set_row_enabled(self, attr, on):
        self._widgets[attr].setEnabled(on)
        slider = self._sliders.get(attr)
        if slider is not None:
            slider.setEnabled(on)

    def _apply_step_mode(self):
        """台阶数与目标踏步高互斥：谁在驱动就启用谁，另一个置灰。

        ByRiser 下节点的 stepCount 属性并不会被写回（compute 里不能改属性），
        所以这里把实际生效的推导值回填到控件，避免面板显示 12、几何却是 20 级。
        """
        node = self.target()
        if not node or not cmds.objExists(node):
            return
        p = clamp_params(self._current_params())
        by_riser = p.step_mode == BY_RISER
        self._set_row_enabled("targetRiser", by_riser)
        self._set_row_enabled("stepCount", not by_riser)
        if by_riser:
            self._widgets["stepCount"].setValue(p.step_count)
            slider = self._sliders.get("stepCount")
            if slider is not None:
                slider.setValue(to_slider(_SPECS["stepCount"], p.step_count))

    # ---------- 目标管理 ----------
    def refresh_targets(self):
        nodes = cmds.ls(type="stairGenerator") or []
        cur = self.target()
        self._updating = True
        self.combo_target.clear()
        self.combo_target.addItems(nodes)
        self._updating = False
        if cur in nodes:
            self.combo_target.setCurrentText(cur)
        self._on_target_changed()

    def _on_target_changed(self, *_):
        self._kill_jobs()
        node = self.target()
        ok = bool(node and cmds.objExists(node))
        for w in self._widgets.values():
            w.setEnabled(ok)
        for slider in self._sliders.values():
            slider.setEnabled(ok)
        self.btn_bake.setEnabled(ok)
        if ok:
            self._from_node()
            for attr in self._widgets:
                self._jobs.append(cmds.scriptJob(
                    attributeChange=[node + "." + attr, self._from_node]))

    def _kill_jobs(self):
        for j in self._jobs:
            if cmds.scriptJob(exists=j):
                cmds.scriptJob(kill=j, force=True)
        self._jobs = []

    # ---------- 按钮 ----------
    def _on_create(self):
        cmds.stairGenCreate()
        self.refresh_targets()
        gens = cmds.ls(type="stairGenerator") or []
        if gens:
            self.combo_target.setCurrentText(gens[-1])

    def _on_bake(self):
        node = self.target()
        # 目标可能已在面板外被删除，下拉框里的名字未必还有效
        if not node or not cmds.objExists(node):
            cmds.warning("目标节点不存在，已刷新列表")
            self.refresh_targets()
            return
        tf = _transform_of(node)
        # 只烘焙仍连着生成节点的活楼梯
        if not tf or not bake.is_stair(tf):
            cmds.warning("目标不是活的程序化楼梯，无法烘焙")
            self.refresh_targets()
            return
        try:
            bake.bake(tf)
        except Exception as e:
            # Qt 槽函数里抛异常会被吞掉，这里转成脚本编辑器可见的告警
            cmds.warning("烘焙失败：%s" % e)
            return
        self.refresh_targets()

    def closeEvent(self, event):
        self._kill_jobs()
        super().closeEvent(event)


def _transform_of(gen_node):
    """生成节点 -> 所属楼梯 transform"""
    # 必须给 shapes=True：listConnections 对 DAG 节点默认回 transform，
    # type="mesh" 只过滤不改变返回层级，漏了它这里会拿到 transform 再求父级而得到 None
    shapes = cmds.listConnections(gen_node + ".outTreadMesh", type="mesh", shapes=True) or []
    if not shapes:
        return None
    parents = cmds.listRelatives(shapes[0], parent=True)
    return parents[0] if parents else None
