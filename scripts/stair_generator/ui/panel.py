"""PySide6 参数面板：标题栏 + 操作行 + 梯型选择器 + 三页签参数区 + 底部操作栏

面板只负责「控件 <-> 节点属性」的搬运：控件本身在 rows / shape_selector，
配色与尺寸全在 theme，参数表在 params，文案表在 i18n，这里不复制任何一份。

中英切换只作用于面板这一层：控件全部按中文搭好，再由 retranslate() 整体换文案，
所以切语言既不重建面板也不碰节点。
"""
from PySide6 import QtCore, QtWidgets
from shiboken6 import wrapInstance
import maya.OpenMayaUI as omui
import maya.cmds as cmds

from .. import bake, i18n
from ..params import (BY_RISER, L_SHAPE, PANEL_TABS, PARAMS, SPIRAL, U_SHAPE,
                      StairParams, clamp_params)
from . import theme
from .rows import ComboRow, SliderRow
from .shape_selector import ShapeSelector

_panel = None

_SPECS = {s["attr"]: s for s in PARAMS}

SHAPE_ATTR = "stairType"        # 梯型由顶部选择器承担，不进页签
from .. import __version__

VERSION = "V" + __version__      # 单一真源在 stair_generator/__init__.py

# 分组只对部分梯型有意义：无关时整组置灰而不是隐藏，面板高度保持稳定
GROUP_SHAPES = {
    "转折": (L_SHAPE, U_SHAPE),
    "螺旋": (SPIRAL,),
}

# 语言选项存进 Maya 的 optionVar，重启 Maya 后仍然生效。
# i18n 刻意不 import maya，所以读写这两下留在面板层。
LANG_OPTION_VAR = "stairGenLang"

# 注意：params.clamp_notes() 那几条钳制说明不在翻译范围内。它们由 node.py 经
# MGlobal.displayWarning 抛出，属于 DG 层诊断而不是面板文案；要翻就得把语言一路
# 穿到节点里去，得不偿失。故意保持中文。


def maya_main_window():
    return wrapInstance(int(omui.MQtUtil.mainWindow()), QtWidgets.QWidget)


def read_lang():
    """从 optionVar 读语言；没存过或存了非法值都退回默认语言"""
    if cmds.optionVar(exists=LANG_OPTION_VAR):
        lang = cmds.optionVar(q=LANG_OPTION_VAR)
        if lang in i18n.LANGS:
            return lang
    return i18n.DEFAULT_LANG


def write_lang(lang):
    """把语言落盘到 optionVar，供下次开 Maya 时读回"""
    cmds.optionVar(sv=(LANG_OPTION_VAR, lang))


def _retranslate_child(widget, lang):
    """驱动子控件换语言。

    契约里 setLang / retranslate 两种命名都允许，取到哪个用哪个；两个都没有说明
    子控件根本没接上换语言，直接抛出比默默留着一堆中文标签好查。
    """
    fn = getattr(widget, "setLang", None) or getattr(widget, "retranslate", None)
    if fn is None:
        raise AttributeError("%s 缺少 setLang/retranslate，无法切换语言"
                             % type(widget).__name__)
    fn(lang)


def show():
    global _panel
    if _panel is None:
        _panel = StairPanel(parent=maya_main_window())
    _panel.show()
    _panel.raise_()
    _panel.refresh_targets()


def _named(widget, name):
    """挂上 objectName —— theme 里的 QSS 全靠它定位控件"""
    widget.setObjectName(name)
    return widget


class StairPanel(QtWidgets.QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("楼梯生成器")
        self.setObjectName("stairPanel")
        self.setFixedWidth(theme.PANEL_WIDTH)
        self._jobs = []
        self._rows = {}          # attr -> SliderRow / ComboRow
        self._groups = {}        # 分组标题 -> 分组容器（按梯型整体置灰用）
        self._group_captions = {}   # 分组标题 -> 标题 QLabel（换语言时重写文字）
        self._tabs = []          # [(按钮, 圆点, 文字), ...]
        self._updating = False
        self._lang = read_lang()
        self._build_ui()
        # 控件一律按中文原文搭好，再整体换一次语言：启动路径与切换路径共用同一段代码，
        # 不会出现「切过去有、开面板没有」的漏译死角
        self.retranslate()
        self._on_tab(0)

    # ---------- UI 搭建 ----------
    def _build_ui(self):
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(self._build_title())
        lay.addWidget(self._build_action())
        lay.addWidget(self._build_shape())
        lay.addWidget(self._build_tab_bar())
        lay.addWidget(self._build_body())
        lay.addStretch(1)
        lay.addWidget(self._build_footer())

    def _build_title(self):
        bar = _named(QtWidgets.QFrame(), "titleBar")
        bar.setFixedHeight(theme.TITLE_H)
        h = QtWidgets.QHBoxLayout(bar)
        h.setContentsMargins(12, 0, 12, 0)
        h.setSpacing(10)
        mark = _named(QtWidgets.QLabel("S"), "titleMark")
        mark.setFixedSize(18, 18)
        mark.setAlignment(QtCore.Qt.AlignCenter)
        h.addWidget(mark)
        self.lbl_title = _named(QtWidgets.QLabel("楼梯生成器"), "titleText")
        h.addWidget(self.lbl_title)
        h.addWidget(_named(QtWidgets.QLabel(VERSION), "titleVersion"))
        h.addStretch(1)
        # 语言切换紧贴关闭按钮左侧。按钮上显示的是「点下去会切到哪一种语言」，
        # 所以中文界面写 EN、英文界面写 中，文字由 retranslate 统一填。
        self.btn_lang = _named(QtWidgets.QToolButton(), "langToggle")
        self.btn_lang.setCheckable(True)
        self.btn_lang.setFixedSize(theme.LANG_W, theme.CLOSE_SIZE)
        self.btn_lang.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_lang.clicked.connect(self._on_lang_toggle)
        h.addWidget(self.btn_lang)
        btn_close = _named(QtWidgets.QToolButton(), "titleClose")
        btn_close.setText("✕")
        btn_close.setFixedSize(theme.CLOSE_SIZE, theme.CLOSE_SIZE)
        btn_close.clicked.connect(self.close)
        h.addWidget(btn_close)
        # 标题栏底部的主题色发丝线：单独一条 1px QFrame，QSS 给它渐隐横向渐变
        wrap = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(wrap)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(bar)
        hairline = _named(QtWidgets.QFrame(), "titleHairline")
        hairline.setFixedHeight(1)
        v.addWidget(hairline)
        return wrap

    def _build_action(self):
        bar = _named(QtWidgets.QFrame(), "actionRow")
        h = QtWidgets.QHBoxLayout(bar)
        h.setContentsMargins(12, 12, 12, 12)
        h.setSpacing(8)
        self.btn_create = _named(QtWidgets.QPushButton("创建楼梯"), "btnCreate")
        self.btn_create.setFixedHeight(theme.ACTION_H)
        # 按钮不许被下拉框挤扁，否则中文会被截断
        self.btn_create.setSizePolicy(QtWidgets.QSizePolicy.Fixed,
                                      QtWidgets.QSizePolicy.Fixed)
        self.combo_target = _named(QtWidgets.QComboBox(), "comboTarget")
        self.combo_target.setFixedHeight(theme.ACTION_H)
        h.addWidget(self.btn_create)
        h.addWidget(self.combo_target, 1)
        self.btn_create.clicked.connect(self._on_create)
        self.combo_target.currentTextChanged.connect(self._on_target_changed)
        return bar

    def _build_shape(self):
        bar = _named(QtWidgets.QFrame(), "shapeBar")
        v = QtWidgets.QVBoxLayout(bar)
        v.setContentsMargins(12, 12, 12, 12)
        v.setSpacing(7)
        self.lbl_shape = _named(QtWidgets.QLabel("梯型"), "sectionCaption")
        v.addWidget(self.lbl_shape)
        self.shape = ShapeSelector(bar)
        self.shape.shapeChanged.connect(self._on_shape_changed)
        v.addWidget(self.shape)
        return bar

    def _build_tab_bar(self):
        bar = _named(QtWidgets.QFrame(), "tabBar")
        bar.setFixedHeight(theme.TAB_H)
        h = QtWidgets.QHBoxLayout(bar)
        h.setContentsMargins(12, 0, 12, 0)
        h.setSpacing(2)
        group = QtWidgets.QButtonGroup(self)
        group.setExclusive(True)
        for i, (title, _accent, _groups) in enumerate(PANEL_TABS):
            # 用 QRadioButton 而非 QPushButton：::indicator 直接就是设计稿要的 5px 主题色圆点，
            # :checked 又能出 2px 下划线，全在 QSS 里搞定，不用挂动态属性再 unpolish
            btn = _named(QtWidgets.QRadioButton(title), "tabButton")
            btn.setFixedHeight(theme.TAB_H)
            group.addButton(btn, i)
            h.addWidget(btn)
            self._tabs.append(btn)
        h.addStretch(1)
        group.idClicked.connect(self._on_tab)
        return bar

    def _build_body(self):
        self.body = _named(QtWidgets.QStackedWidget(), "tabBody")
        for _title, _accent, groups in PANEL_TABS:
            page = _named(QtWidgets.QWidget(), "tabPage")
            v = QtWidgets.QVBoxLayout(page)
            v.setContentsMargins(14, 14, 14, 4)
            v.setSpacing(14)
            for gtitle, attrs in groups:
                box = self._build_group(gtitle, attrs)
                self._groups[gtitle] = box
                v.addWidget(box)
            self.body.addWidget(page)
        return self.body

    def _build_group(self, title, attrs):
        """一个分组 = 标题（文字 + 渐隐横线）+ 若干控件行"""
        box = _named(QtWidgets.QWidget(), "group")
        v = QtWidgets.QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(9)
        head = QtWidgets.QWidget()
        hh = QtWidgets.QHBoxLayout(head)
        hh.setContentsMargins(0, 0, 0, 0)
        hh.setSpacing(8)
        caption = _named(QtWidgets.QLabel(title), "groupCaption")
        self._group_captions[title] = caption     # 分组标题唯一，换语言时按标题回查
        hh.addWidget(caption)
        rule = _named(QtWidgets.QFrame(), "groupRule")
        rule.setFixedHeight(1)
        rule.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        hh.addWidget(rule, 1)
        v.addWidget(head)
        rows = QtWidgets.QWidget()
        rv = QtWidgets.QVBoxLayout(rows)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(7)
        for attr in attrs:
            spec = _SPECS[attr]
            row = ComboRow(spec, rows) if spec["kind"] == "enum" else SliderRow(spec, rows)
            row.valueChanged.connect(lambda v_, a=attr: self._to_node(a, v_))
            self._rows[attr] = row
            rv.addWidget(row)
        v.addWidget(rows)
        return box

    def _build_footer(self):
        bar = _named(QtWidgets.QFrame(), "footer")
        h = QtWidgets.QHBoxLayout(bar)
        h.setContentsMargins(14, 14, 14, 14)
        h.setSpacing(8)
        self.btn_bake = _named(QtWidgets.QPushButton("烘焙定型"), "btnBake")
        self.btn_bake.setFixedHeight(theme.FOOTER_BTN_H)
        # 琥珀色圆点单独做成 QLabel，QSS 没法给按钮文字前缀一个可着色的点
        bl = QtWidgets.QHBoxLayout(self.btn_bake)
        bl.setContentsMargins(14, 0, 14, 0)
        dot = _named(QtWidgets.QLabel(), "bakeDot")
        dot.setFixedSize(6, 6)
        bl.addWidget(dot)
        bl.addStretch(1)
        self.btn_reset = _named(QtWidgets.QToolButton(), "btnReset")
        self.btn_reset.setText("↺")
        self.btn_reset.setFixedSize(38, theme.FOOTER_BTN_H)
        self.btn_reset.setToolTip("恢复全部参数默认值")
        h.addWidget(self.btn_bake, 1)
        h.addWidget(self.btn_reset)
        self.btn_bake.clicked.connect(self._on_bake)
        self.btn_reset.clicked.connect(self._on_reset)
        return bar

    # ---------- 语言 ----------
    def _t(self, text):
        """按当前语言取文案；查不到就退回中文原文，漏译不该让槽函数中断"""
        return i18n.tr(text, self._lang)

    def _on_lang_toggle(self):
        """翻转语言 -> 落盘 optionVar -> 就地重刷文案"""
        self._lang = "en" if self._lang == "zh" else "zh"
        write_lang(self._lang)
        self.retranslate()

    def retranslate(self):
        """按当前语言重刷全部可见文案。

        三条硬性约束：
          1. 不重建任何控件——布局、滚动位置、当前页签、下拉选中项全部原地保留；
          2. 不写节点——重填下拉会触发 currentIndexChanged，整段用 _updating 上锁，
             绕回来的 _to_node 会在第一行就返回；
          3. 幂等——文案一律从 params / i18n 里的中文原文现取，绝不拿控件上的当前
             文字回译；否则切到英文后再调一次，就成了拿英文当键去查表，全表落空。
        """
        lang = self._lang
        prev, self._updating = self._updating, True
        try:
            self.setWindowTitle(self._t("楼梯生成器"))
            self.lbl_title.setText(self._t("楼梯生成器"))
            self.btn_lang.setText("中" if lang == "en" else "EN")
            self.btn_lang.setChecked(lang == "en")   # setChecked 只发 toggled，不会绕回点击槽
            self.btn_lang.setToolTip(self._t("切换界面语言"))
            self.btn_create.setText(self._t("创建楼梯"))
            self.lbl_shape.setText(self._t("梯型"))
            _retranslate_child(self.shape, lang)
            for btn, (title, _accent, _groups) in zip(self._tabs, PANEL_TABS):
                btn.setText(self._t(title))
            for title, caption in self._group_captions.items():
                caption.setText(self._t(title))
            for row in self._rows.values():
                _retranslate_child(row, lang)        # 行标签 + 下拉选项（选中项由行自己保住）
            self.btn_bake.setText(self._t("烘焙定型"))
            self.btn_reset.setToolTip(self._t("恢复全部参数默认值"))
        finally:
            self._updating = prev

    # ---------- 页签 ----------
    def _on_tab(self, index):
        """切页 = 换主题色：滑杆填充、手柄辉光、焦点边框整体跟着变"""
        self.body.setCurrentIndex(index)
        for i, btn in enumerate(self._tabs):
            btn.setChecked(i == index)
        self.setStyleSheet(theme.stylesheet(PANEL_TABS[index][1]))

    # ---------- 数据流 ----------
    def target(self):
        return self.combo_target.currentText() or None

    def _to_node(self, attr, value):
        node = self.target()
        if self._updating or not node or not cmds.objExists(node):
            return
        if _SPECS[attr]["kind"] != "float":
            value = int(round(value))     # 滑杆行统一发 float，int 属性得取整
        cmds.setAttr(node + "." + attr, value)
        if attr in ("stepMode", "stepCount", "targetRiser", "totalHeight"):
            self._apply_step_mode()       # 推导值即时回填，不必等 scriptJob

    def _from_node(self):
        node = self.target()
        if not node or not cmds.objExists(node):
            return
        self._updating = True
        try:
            for attr, row in self._rows.items():
                row.setValue(cmds.getAttr(node + "." + attr))
            shape = int(cmds.getAttr(node + "." + SHAPE_ATTR))
            self.shape.setShape(shape)
            self._apply_shape_groups(shape)
            self._apply_step_mode()   # 仍在 _updating 内，置灰与回填不会写回节点
        finally:
            self._updating = False

    def _current_params(self):
        """把节点上的全部属性读成 StairParams，好复用纯 Python 层的推导逻辑"""
        node = self.target()
        return StairParams(**{s["field"]: cmds.getAttr(node + "." + s["attr"])
                              for s in PARAMS})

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
        self._rows["targetRiser"].setRowEnabled(by_riser)
        self._rows["stepCount"].setRowEnabled(not by_riser)
        if by_riser:
            # 回填期间上锁，防止控件把推导值当成用户输入写回节点
            prev, self._updating = self._updating, True
            try:
                self._rows["stepCount"].setValue(p.step_count)
            finally:
                self._updating = prev

    def _apply_shape_groups(self, shape):
        """按梯型置灰无关分组（转折只对 L/U、螺旋只对 Spiral 有意义）"""
        for title, box in self._groups.items():
            shapes = GROUP_SHAPES.get(title)
            box.setEnabled(shapes is None or shape in shapes)

    def _on_shape_changed(self, index):
        self._to_node(SHAPE_ATTR, index)
        self._apply_shape_groups(index)
        self._apply_step_mode()       # 非直行梯型的最小阶数不同，推导值可能变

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
        for row in self._rows.values():
            row.setRowEnabled(ok)
        self.shape.setEnabled(ok)
        self.btn_bake.setEnabled(ok)
        self.btn_reset.setEnabled(ok)
        if not ok:
            return
        self._from_node()
        # 每个属性挂一个 scriptJob：外部改属性（通道盒 / 撤销）面板也跟着刷新
        for attr in _SPECS:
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
            cmds.warning(self._t("目标节点不存在，已刷新列表"))
            self.refresh_targets()
            return
        tf = _transform_of(node)
        # 只烘焙仍连着生成节点的活楼梯
        if not tf or not bake.is_stair(tf):
            cmds.warning(self._t("目标不是活的程序化楼梯，无法烘焙"))
            self.refresh_targets()
            return
        # 烘焙会删掉活楼梯、参数从此不可调，动手前先确认
        ans = QtWidgets.QMessageBox.question(
            self, self._t("烘焙定型"),
            self._t("烘焙后「%s」将变成静态模型，参数不可再调整。\n确定继续吗？") % tf,
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No)
        if ans != QtWidgets.QMessageBox.Yes:
            return
        try:
            bake.bake(tf)
        except Exception as e:
            # Qt 槽函数里抛异常会被吞掉，这里转成脚本编辑器可见的告警
            cmds.warning(self._t("烘焙失败：%s") % e)
            return
        self.refresh_targets()

    def _on_reset(self):
        """全部参数恢复 StairParams 的默认值，整体一步撤销"""
        node = self.target()
        if not node or not cmds.objExists(node):
            cmds.warning(self._t("目标节点不存在，已刷新列表"))
            self.refresh_targets()
            return
        d = StairParams()
        cmds.undoInfo(openChunk=True, chunkName="stairReset")
        try:
            for s in PARAMS:
                cmds.setAttr(node + "." + s["attr"], getattr(d, s["field"]))
        finally:
            cmds.undoInfo(closeChunk=True)
        self._from_node()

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
