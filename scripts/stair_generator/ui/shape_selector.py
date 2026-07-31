"""梯型选择器：4 个图标按钮一行排开，单选语义

选项个数与顺序都从 params.PARAMS 的 stairType 条目读，UI 只补中文标签与字形，
免得选项在两处各写一份、日后加梯型时走样。
"""
from PySide6 import QtCore, QtWidgets

from . import theme
from ..i18n import DEFAULT_LANG, tr
from ..params import PARAMS

# PARAMS 里的英文选项 -> (字形, 中文标签)；表里没有的选项退化成直接显示原名
# 这里的中文标签同时就是 i18n 的翻译键，改字面务必同步 i18n.TEXT
_FACES = {
    "Straight": ("▟", "直行"),
    "L": ("◲", "L型"),
    "U": ("⊐", "U型"),
    "Spiral": ("◉", "螺旋"),
}

CELL_GAP = 6     # 单元格间距（设计稿）


def _cell_text(glyph, label):
    """格子文字：字形在上、标签在下，建构与换语种共用同一种拼法"""
    return "%s\n%s" % (glyph, label)


def _stair_type_spec():
    for spec in PARAMS:
        if spec["attr"] == "stairType":
            return spec
    raise KeyError("PARAMS 里没有 stairType 条目，梯型选择器无法构建")


class ShapeSelector(QtWidgets.QWidget):
    """梯型单选组：对外只发 shapeChanged(索引)，索引即 stairType 的枚举值"""

    shapeChanged = QtCore.Signal(int)

    def __init__(self, parent=None, lang=DEFAULT_LANG):
        super().__init__(parent)
        self._lang = lang                    # 当前语种由 panel 传入，控件自己不读全局
        self._options = tuple(_stair_type_spec()["options"])
        self._group = QtWidgets.QButtonGroup(self)
        self._group.setExclusive(True)       # 单选：选中新的会自动弹起旧的
        grid = QtWidgets.QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(CELL_GAP)
        for i, opt in enumerate(self._options):
            glyph, label = _FACES.get(opt, (opt, opt))
            btn = self._make_cell(glyph, tr(label, lang))
            self._group.addButton(btn, i)    # 按钮 id 即枚举值
            grid.addWidget(btn, 0, i)
            # 列等分，否则格子宽度会随字形宽窄参差不齐
            grid.setColumnStretch(i, 1)
        # idClicked 只在用户点击时发出，程序化的 setShape 天然不会绕回来
        self._group.idClicked.connect(self.shapeChanged.emit)

    def setLang(self, lang):
        """换语种：只重写四个格子的文字，按钮 id 与选中态一概不动

        改文字不会触发 idClicked，所以这里不必屏蔽信号，也就不会误发 shapeChanged。
        """
        self._lang = lang
        for i, opt in enumerate(self._options):
            btn = self._group.button(i)
            if btn is None:                  # 理论上不会缺，缺了也不该连累其余格子
                continue
            glyph, label = _FACES.get(opt, (opt, opt))
            btn.setText(_cell_text(glyph, tr(label, lang)))

    def _make_cell(self, glyph, label):
        """一个梯型格子：字形在上、标签在下，两行都是按钮自己的文字（label 已按语种译好）

        刻意不往按钮里塞子 QLabel：theme 的 QSS 只认 #shapeCell 这一个名字，
        字号与 :checked 选中色都设在按钮上，子控件挂不上这些规则会变成一块没主题的死字。
        换行交给 QToolButton 自己排版，选中时整格连字一起变色。
        """
        btn = QtWidgets.QToolButton(self)
        btn.setObjectName("shapeCell")       # 圆角、配色、选中态全部由 theme 的 QSS 负责
        btn.setCheckable(True)
        btn.setToolButtonStyle(QtCore.Qt.ToolButtonTextOnly)   # 无图标，显式走纯文字绘制
        btn.setText(_cell_text(glyph, label))
        btn.setFixedHeight(theme.SHAPE_CELL_H)
        btn.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        btn.setCursor(QtCore.Qt.PointingHandCursor)
        return btn

    def shape(self):
        """当前梯型索引；一个都没选中时返回 -1"""
        return self._group.checkedId()

    def setShape(self, index):
        """程序化选中，不发 shapeChanged；索引越界则原样不动"""
        btn = self._group.button(int(index))
        if btn is not None:
            btn.setChecked(True)
