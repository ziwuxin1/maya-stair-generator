"""参数行控件：数值行（滑杆 + 数值框）与枚举行（下拉）

这两个控件只负责取值与显示，绝不直接碰节点——写回 Maya 由 panel 统一负责。
这样一个参数通往节点只有一条路径，undo chunk 与防回环都只需在一处照顾。
"""
from PySide6 import QtCore, QtWidgets
import maya.cmds as cmds

from . import theme
from ..i18n import DEFAULT_LANG, tr, tr_option
from ..params import from_slider, to_slider

LABEL_GAP = 10       # 标签与控件之间的间距（设计稿间距刻度）
SLIDER_HIT_H = 18    # 轨道只有 3px 高，按 18px 的命中区域才好抓


class _RowBase(QtWidgets.QWidget):
    """一行的骨架：78px 右对齐标签 + 控件，行高 22"""

    def __init__(self, spec, parent=None, lang=DEFAULT_LANG):
        super().__init__(parent)
        self._spec = spec
        self._lang = lang            # 当前语种由 panel 传入，控件自己不读全局
        self._updating = False       # 程序化赋值期间置位，防止把值又发回外面
        self.setFixedHeight(theme.ROW_H)
        self._lay = QtWidgets.QHBoxLayout(self)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.setSpacing(LABEL_GAP)
        self._label = QtWidgets.QLabel(tr(spec["label"], lang), self)
        self._label.setObjectName("rowLabel")
        self._label.setFixedWidth(theme.LABEL_W)
        self._label.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        self._lay.addWidget(self._label)

    def attr(self):
        """本行对应的 Maya 属性名，panel 据此写回节点"""
        return self._spec["attr"]

    def setLang(self, lang):
        """就地换语种：只改显示文字，不碰取值，也绝不重建控件

        PARAMS 里的中文 label 本身就是翻译键，所以这里查表即可。
        """
        self._lang = lang
        self._label.setText(tr(self._spec["label"], lang))

    def setRowEnabled(self, on):
        """整行置灰：Qt 会把 disabled 传给子控件，配色交给 theme 里的 :disabled 规则"""
        self.setEnabled(bool(on))


class SliderRow(_RowBase):
    """数值参数：标签 + 滑杆 + 数值框，对外只发一个 valueChanged(float)"""

    valueChanged = QtCore.Signal(float)

    def __init__(self, spec, parent=None, lang=DEFAULT_LANG):
        super().__init__(spec, parent, lang)
        self._field = self._make_field(spec)
        self._slider = QtWidgets.QSlider(QtCore.Qt.Horizontal, self)
        self._slider.setObjectName("paramSlider")
        self._slider.setFixedHeight(SLIDER_HIT_H)
        # 量程一律取自 PARAMS，滑杆刻度换算复用 params 里的那对函数
        self._slider.setRange(to_slider(spec, spec["min"]), to_slider(spec, spec["max"]))
        self._lay.addWidget(self._slider, 1)
        self._lay.addWidget(self._field)

        self._slider.valueChanged.connect(self._on_slider)
        self._field.valueChanged.connect(self._on_field)
        # 一次拖动 = 一步撤销：按下开 chunk、松开关闭，否则拖一下会刷爆 undo 队列
        self._slider.sliderPressed.connect(
            lambda: cmds.undoInfo(openChunk=True, chunkName="stairSlider"))
        self._slider.sliderReleased.connect(lambda: cmds.undoInfo(closeChunk=True))

    @staticmethod
    def _make_field(spec):
        """数值框：int 用 QSpinBox，float 保留 1 位小数与滑杆刻度对齐"""
        if spec["kind"] == "int":
            box = QtWidgets.QSpinBox()
        else:
            box = QtWidgets.QDoubleSpinBox()
            box.setDecimals(1)       # 与 params.SLIDER_SCALE 的 1 位小数一致
        box.setObjectName("paramField")
        box.setRange(spec["min"], spec["max"])
        box.setFixedWidth(theme.FIELD_W)
        box.setFixedHeight(theme.ROW_H)
        box.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
        # 关掉逐键回调：手打 240 不再经 2、24 两个中间值去刷节点，改为回车/失焦时生效
        box.setKeyboardTracking(False)
        return box

    def _on_slider(self, tick):
        """滑杆 -> 数值框；再由数值框统一发信号，保证对外只有一条路径"""
        if self._updating:
            return
        self._field.setValue(from_slider(self._spec, tick))

    def _on_field(self, value):
        self._sync_slider(value)
        if self._updating:
            return
        self.valueChanged.emit(float(value))

    def _sync_slider(self, value):
        """数值框 -> 滑杆；期间置 _updating，防止绕回 _on_slider 形成回环"""
        prev, self._updating = self._updating, True
        try:
            self._slider.setValue(to_slider(self._spec, value))
        finally:
            self._updating = prev

    def value(self):
        """int 参数回 int、float 参数回 float，取值以数值框为准"""
        return self._field.value()

    def setValue(self, v):
        """程序化赋值：同步滑杆与数值框，且不把值再发回外面"""
        prev, self._updating = self._updating, True
        try:
            self._field.setValue(v)
            # 再显式对一次刻度：v 与当前值相等时数值框不发信号，滑杆就不会被带上
            self._slider.setValue(to_slider(self._spec, self._field.value()))
        finally:
            self._updating = prev


class ComboRow(_RowBase):
    """枚举参数：标签 + 下拉。选项一律来自 PARAMS，不在 UI 里另写一份。"""

    valueChanged = QtCore.Signal(int)

    def __init__(self, spec, parent=None, lang=DEFAULT_LANG):
        super().__init__(spec, parent, lang)
        self._combo = QtWidgets.QComboBox(self)
        self._combo.setObjectName("paramCombo")
        self._combo.setFixedWidth(theme.COMBO_W)
        self._combo.setFixedHeight(theme.ROW_H)
        self._combo.addItems(self._items(lang))
        self._lay.addWidget(self._combo)
        self._lay.addStretch(1)      # 下拉固定 118px，右侧留白
        self._combo.currentIndexChanged.connect(self._on_combo)

    def _items(self, lang):
        """按语种把 PARAMS 的英文选项译成显示文本；选项顺序即枚举值，不许打乱"""
        return [tr_option(opt, lang) for opt in self._spec["options"]]

    def setLang(self, lang):
        """换语种：重填选项文字，选中项与对外信号都不受影响

        重填必须 clear + addItems，而这会连发 currentIndexChanged（先 -1 再 0），
        所以既 blockSignals 掐掉信号，又置 _updating 兜底 —— 少一层都可能把
        选项 0 当成用户输入写回节点。
        """
        super().setLang(lang)
        index = self._combo.currentIndex()
        prev, self._updating = self._updating, True
        blocked = self._combo.blockSignals(True)
        try:
            self._combo.clear()
            self._combo.addItems(self._items(lang))
            self._combo.setCurrentIndex(index)   # 索引即枚举值，原样还原
        finally:
            self._combo.blockSignals(blocked)
            self._updating = prev

    def _on_combo(self, index):
        if self._updating:
            return
        self.valueChanged.emit(int(index))

    def value(self):
        """枚举值即下拉索引，与 PARAMS 里 options 的顺序一一对应"""
        return self._combo.currentIndex()

    def setValue(self, v):
        """程序化赋值：不发 valueChanged"""
        prev, self._updating = self._updating, True
        try:
            self._combo.setCurrentIndex(int(v))
        finally:
            self._updating = prev
