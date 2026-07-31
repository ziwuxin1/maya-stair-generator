"""面板主题：设计令牌 + 几何常量 + QSS 生成，纯字符串拼装。

这个模块刻意不 import 任何 Qt / Maya 符号——面板的配色和尺寸是最容易改歪又最难在
Maya 里回归的一层，拆出来才能在普通 Python 环境下被单测直接盯住（见 tests/test_panel_spec.py）。

QSS 的两处硬伤在这里用「预先算好」的方式绕开：
  * 没有 box-shadow：设计稿的辉光只能由控件侧的 QGraphicsDropShadowEffect 施加，
    颜色取 glow(主题色)；QSS 里只负责实色部分。
  * 没有 opacity：设计稿「禁用行整体 40% 不透明」被预先与面板底色混合成 dim_* 实色令牌，
    配合 setEnabled(False) 的 :disabled 选择器落地。
  * 没有 letter-spacing：标题/页签/脚注的字距由控件侧 QFont.setLetterSpacing 补。

============================ objectName 契约 ============================
QSS 全部按 objectName 定位，panel.py / rows.py / shape_selector.py 必须用下列名字：

    stairPanel      面板根 widget
    titleBar        标题栏容器      titleMark 图标 / titleText 标题 / titleVersion 版本号
    titleClose      关闭按钮        titleHairline 标题栏底部的主题色发丝线
    langToggle      中英切换（关闭按钮左侧，显示要切过去的语言：EN / 中）
    actionRow       操作行容器      btnCreate 创建楼梯 / comboTarget 节点下拉
    sectionCaption  区块小标题（梯型）
    shapeCell       梯型格子（QToolButton，checkable）
    tabBar          页签条容器      tabButton 单个页签（QRadioButton，圆点用 ::indicator）
    tabBody         页签内容容器
    groupCaption    分组标题        groupRule 分组标题右侧的渐隐横线
    rowLabel        参数行标签
    paramSlider     参数滑杆        paramField 数值框 / paramCombo 参数下拉
    footer          脚注容器        bakeDot 琥珀色圆点 / btnBake 烘焙 / btnReset 重置
========================================================================
"""

# ---------- 设计令牌：颜色 ----------
# 键名即 QSS 模板里的占位符名，改键名等于改模板，两边必须同步。
COLORS = {
    # 面：从底到浮
    "panel_body": "#1C1E21",
    "raised_bar": "#1F2225",            # 操作行 / 页签条 / 脚注
    "title_grad_top": "#2B2F34",
    "title_grad_bottom": "#22252A",
    "inset_field": "#141618",           # 凹陷输入面
    "slider_groove": "#101214",
    "combo_face": "#272B2E",
    "shape_cell_off": "#232629",
    "shape_cell_on_top": "#2C3A3F",
    "shape_cell_on_bottom": "#20272B",
    "panel_outline": "#08090A",
    "stepper_divider": "#2C3033",       # 数值框上下步进钮之间的分隔线
    "reset_face": "#25292C",
    "footer_btn_top": "#33383C",
    "footer_btn_bottom": "#25292C",

    # 描边 / 分隔
    "border_field": "#34383C",
    "border_numeric": "#383D41",
    "border_combo": "#3D4246",
    "border_tabbar": "#2C3034",
    "border_footer": "#2A2E31",
    "border_footer_btn": "#43484C",
    "border_reset": "#3A3F43",
    "rule_line": "#33373B",             # 分组标题横线的起始色，向右渐隐

    # 字
    "text_primary": "#EAEEF1",
    "text_value": "#E8ECEF",
    "text_combo": "#D6DBDF",
    "text_label": "#949B9F",
    "text_caption": "#7D858A",
    "text_caption_alt": "#6B7378",      # 区块小标题（比分组标题再淡一档）
    "text_muted": "#5F666B",
    "text_target": "#C6CCD1",           # 节点下拉里的节点名
    "text_on_primary": "#04222A",       # 压在青色主按钮上的深色字
    "text_white": "#FFFFFF",
    "footer_text": "#E6EBEE",
    "reset_glyph": "#9AA1A6",
    "mark_glyph": "#05242C",

    # 页签
    "tab_active": "#EEF4F7",
    "tab_inactive": "#7B8388",
    "tab_hover": "#E6EDF1",
    "tab_dot_off": "#4A5054",

    # 梯型格子
    "shape_off": "#8F979C",
    "shape_on": "#DFF7FC",

    # 箭头
    "arrow_stepper": "#8B9195",
    "arrow_stepper_hover": "#06232B",   # 步进钮悬停时底色转青，箭头改用深色
    "arrow_combo": "#767C80",
    "arrow_target": "#666C70",

    # 主题色与功能色
    "accent_cyan": "#4FD3EA",
    "accent_green": "#8FC06A",
    "accent_violet": "#A48CE0",
    "accent_bake": "#D9A24A",
    "accent_close": "#B8382B",
    "primary_top": "#4FD3EA",
    "primary_bottom": "#2794AD",
    "primary_hover_top": "#67DCF1",
    "primary_hover_bottom": "#31A5C0",
    "mark_top": "#6EE0F5",
    "mark_bottom": "#1C7C94",

    # 滑块
    "handle_face": "#F0F4F6",
    "handle_border": "#0B0C0D",

    # 禁用态：设计稿是「整行 opacity .4」，QSS 没有 opacity，
    # 这里按 0.4 与面板底色 #1C1E21 混合后的实色预先算好。
    "dim_caption": "#42474B",
    "dim_label": "#4C5053",
    "dim_value": "#6E7073",
    "dim_combo": "#666A6D",
    "dim_arrow": "#484C4F",
    "dim_handle": "#707376",
    "dim_fill": "#2B3033",              # 滑杆填充在禁用态的替身（与主题色无关）
    "dim_inset": "#181A1D",
    "dim_combo_face": "#202326",
    "dim_border_numeric": "#272A2D",
    "dim_border_combo": "#292C2F",
}

# 三个页签的主题色。必须与 params.PANEL_TABS 里的一致（test_panel_spec 会逐字比对）。
ACCENTS = {
    "主体": "#4FD3EA",
    "结构": "#8FC06A",
    "形态": "#A48CE0",
}

# ---------- 设计令牌：几何 ----------
PANEL_WIDTH = 400       # 面板固定宽度
ROW_H = 26              # 参数行（滑杆 / 数值框 / 下拉）
ACTION_H = 30           # 操作行按钮与节点下拉
TAB_H = 32              # 页签
FOOTER_BTN_H = 34       # 脚注按钮
TITLE_H = 40            # 标题栏
SHAPE_CELL_H = 46       # 梯型格子

LABEL_W = 100           # 参数行标签（右对齐）。英文比中文长：Tread Thickness 实测需 95px
FIELD_W = 80            # 数值框（含右侧 14px 步进列）
COMBO_W = 128           # 参数下拉
RESET_W = 38            # 重置按钮
STEPPER_W = 14          # 数值框右侧步进列
SLIDER_HIT_H = 18       # 滑杆命中区：轨道只有 3px，靠这个高度才好抓
MARK_SIZE = 18          # 标题栏图标
CLOSE_SIZE = 22         # 标题栏关闭按钮（语言切换按钮同高）
LANG_W = 26             # 标题栏语言切换按钮的宽度：装的是两个字符而不是一个字形，比关闭钮宽

RADIUS_FIELD = 4        # 数值框 / 下拉
RADIUS_BUTTON = 5       # 按钮 / 梯型格子
RADIUS_PANEL = 8        # 面板外框（仅浮动窗生效，停靠进 Maya 后由宿主接管）

# 间距刻度（设计稿：2 / 5 / 6 / 7 / 8 / 10 / 12 / 14）
PAD_BAR = 12            # 操作行内边距
PAD_BODY = 14           # 页签内容 / 脚注内边距
GAP_GROUP = 14          # 分组之间
GAP_ROW = 7             # 分组内行之间
GAP_CONTROL = 10        # 行内：标签 / 滑杆 / 数值框之间
GAP_CELL = 6            # 梯型格子之间
GAP_TAB = 2             # 页签之间
GAP_ACTION = 8          # 操作行、脚注内按钮之间


def glow(hex_color, alpha_hex="55"):
    """辉光色 = 主题色 + 33% alpha 后缀（#RRGGBBAA），供控件侧的阴影特效取用"""
    return hex_color + alpha_hex


# 页签选中态那条下划线的粗细。它不是新的设计尺寸，只是把 QSS 里已经写死的
# border-bottom: 2px 提出来，好让下面反推页签内容盒的高度。
TAB_UNDERLINE_H = 2

# 参数行里数值框与下拉的描边厚度。同样只为反推内容盒高度而提出来：
# 控件被 setFixedHeight(ROW_H) 钉死，内容盒再写满 ROW_H 的话，上下各 1px 描边
# 就挤不进去，表现为悬停/聚焦时那圈主题色描边底边被裁掉。
BORDER_W = 1

# 供 QSS 模板 .format() 用的几何令牌；数字只在上面的常量里写一次。
# tab_content_h 是推导量：QSS 的 min/max-height 只约束内容盒，border-bottom 会额外加高，
# 所以内容盒必须让出下划线那 2px，页签控件的总高才等于 tabBar 固定的 TAB_H。
# ---------- 字号 ----------
# 设计稿的 9.5~13px 是按网页渲染定的，落到 Maya 面板上中文偏小看不清。
# 全部字号都从设计稿基准派生，只调 FONT_SCALE 一个数就能整体缩放。
FONT_SCALE = 1.20

# 字族。设计稿的 CSS 栈是 system-ui / Segoe UI / Microsoft YaHei / PingFang SC，
# 这里按需求把中文字族钉成微软雅黑；UI 变体字距更紧，优先取它，取不到再退回普通版。
# 末尾留 sans-serif 兜底，避免非 Windows 环境下整块字族失效。
FONT_FAMILY = '"Microsoft YaHei UI", "Microsoft YaHei", "微软雅黑", sans-serif'

def _fs(base):
    """设计稿基准字号 × FONT_SCALE。QSS 只接受整数 px，故四舍五入。"""
    return max(1, int(round(base * FONT_SCALE)))


_FONTS = dict(
    fs_caption=_fs(9.5),    # 区块 / 分组小标题、版本号
    fs_shape=_fs(10),       # 梯型格子标签、标题栏图标字形
    fs_label=_fs(11),       # 参数行标签、数值框、下拉
    fs_tab=_fs(11.5),       # 页签、主按钮
    fs_bake=_fs(12),        # 烘焙按钮
    fs_title=_fs(13),       # 标题、关闭与重置字形
)   # 只放字号：test_font_sizes_scale_together 断言这里全是整数，字族单独进 tokens

_GEOMETRY = dict(
    panel_width=PANEL_WIDTH, row_h=ROW_H, action_h=ACTION_H, tab_h=TAB_H,
    tab_underline_h=TAB_UNDERLINE_H, tab_content_h=TAB_H - TAB_UNDERLINE_H,
    border_w=BORDER_W, row_content_h=ROW_H - 2 * BORDER_W,
    footer_btn_h=FOOTER_BTN_H, title_h=TITLE_H, shape_cell_h=SHAPE_CELL_H,
    label_w=LABEL_W, field_w=FIELD_W, combo_w=COMBO_W, reset_w=RESET_W,
    stepper_w=STEPPER_W, slider_hit_h=SLIDER_HIT_H, mark_size=MARK_SIZE,
    close_size=CLOSE_SIZE, lang_w=LANG_W, radius_field=RADIUS_FIELD,
    radius_button=RADIUS_BUTTON, radius_panel=RADIUS_PANEL,
)

# QSS 模板。用 str.format 代入令牌，所以 QSS 自己的花括号一律写成 {{ }}。
# {accent} 是当前页签的主题色，只出现在「跟着页签变色」的地方：
# 滑杆填充、滑块描边、聚焦/悬停描边、页签下划线与圆点。
_QSS_TEMPLATE = """
/* 字族统一挂在面板及其全部后代上。QSS 的字族不会自动往下传，
   所以要显式写通配后代选择器；它特异性最低，压不过下面各条的字号与字重。 */
QWidget#stairPanel, QWidget#stairPanel * {{
    font-family: {font_family};
}}

/* ==================== 面板外壳 ==================== */
QWidget#stairPanel {{
    background: {panel_body};
    border: 1px solid {panel_outline};
    border-radius: {radius_panel}px;
}}

/* ==================== 1. 标题栏 ==================== */
QWidget#titleBar {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 {title_grad_top}, stop:1 {title_grad_bottom});
    min-height: {title_h}px;
    max-height: {title_h}px;
}}
QLabel#titleMark {{
    min-width: {mark_size}px; max-width: {mark_size}px;
    min-height: {mark_size}px; max-height: {mark_size}px;
    border-radius: {radius_button}px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                stop:0 {mark_top}, stop:1 {mark_bottom});
    color: {mark_glyph};
    font-size: {fs_shape}px;
    font-weight: 800;
}}
QLabel#titleText {{
    color: {text_primary};
    font-size: {fs_title}px;
    font-weight: 700;
}}
/* 设计稿 9.5px，QSS 只吃整数像素，统一取 9 */
QLabel#titleVersion {{
    color: {text_muted};
    font-size: {fs_caption}px;
}}
QToolButton#titleClose {{
    min-width: {close_size}px; max-width: {close_size}px;
    min-height: {close_size}px; max-height: {close_size}px;
    border: none;
    border-radius: {radius_field}px;
    background: transparent;
    color: {shape_off};
    font-size: {fs_title}px;
}}
QToolButton#titleClose:hover {{
    background: {accent_close};
    color: {text_white};
}}
/* 中英切换：与 titleClose 同款的标题栏小按钮，只是显示文字而不是字形。
   宽度单开 lang_w（26 > close_size）好装下 "EN" 两个字符；字号降到 caption 档，
   否则 fs_title 的两个字母会顶到圆角上。它是 checkable 的（en 态为选中），
   但选中态刻意不另配配色——按钮显示的本来就是「要切过去的语言」，再变个色反而看不懂。 */
QToolButton#langToggle {{
    min-width: {lang_w}px; max-width: {lang_w}px;
    min-height: {close_size}px; max-height: {close_size}px;
    border: none;
    border-radius: {radius_field}px;
    background: transparent;
    color: {shape_off};
    font-size: {fs_caption}px;
    font-weight: 700;
}}
QToolButton#langToggle:hover {{
    background: {combo_face};
    color: {text_primary};
}}
/* 标题栏底边的主题色发丝线，向右 60% 处渐隐 */
QFrame#titleHairline {{
    min-height: 1px; max-height: 1px;
    border: none;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                stop:0 {accent_cyan}, stop:0.6 rgba(0, 0, 0, 0));
}}

/* ==================== 2. 操作行 ==================== */
QWidget#actionRow {{
    background: {raised_bar};
}}
QPushButton#btnCreate {{
    min-height: {action_h}px; max-height: {action_h}px;
    padding: 0 16px;
    border: none;
    border-radius: {radius_button}px;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 {primary_top}, stop:1 {primary_bottom});
    color: {text_on_primary};
    font-size: {fs_label}px;
    font-weight: 800;
}}
QPushButton#btnCreate:hover {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 {primary_hover_top}, stop:1 {primary_hover_bottom});
}}
QPushButton#btnCreate:pressed {{
    background: {primary_bottom};
}}
QPushButton#btnCreate:disabled {{
    background: {combo_face};
    color: {text_muted};
}}
QComboBox#comboTarget {{
    min-height: {action_h}px; max-height: {action_h}px;
    padding-left: 8px;
    border: 1px solid {border_field};
    border-radius: {radius_button}px;
    background: {inset_field};
    color: {text_target};
    font-size: {fs_label}px;
}}
QComboBox#comboTarget:hover, QComboBox#comboTarget:focus {{
    border-color: {accent};
}}
QComboBox#comboTarget:disabled {{
    color: {dim_value};
    border-color: {dim_border_numeric};
    background: {dim_inset};
}}
QComboBox#comboTarget::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 20px;
    border: none;
    background: transparent;
}}
/* 无图标资源，倒三角用「零尺寸 + 三边描边」画出来 */
QComboBox#comboTarget::down-arrow {{
    width: 0px; height: 0px;
    border-left: 4px solid rgba(0, 0, 0, 0);
    border-right: 4px solid rgba(0, 0, 0, 0);
    border-top: 5px solid {arrow_target};
}}

/* ==================== 3. 梯型选择器 ==================== */
QLabel#sectionCaption {{
    color: {text_caption_alt};
    font-size: {fs_caption}px;
}}
QToolButton#shapeCell {{
    min-height: {shape_cell_h}px; max-height: {shape_cell_h}px;
    border: 1px solid {border_field};
    border-radius: {radius_button}px;
    background: {shape_cell_off};
    color: {shape_off};
    font-size: {fs_shape}px;
}}
/* 梯型选择器在页签之上，不随页签换色，恒用主青色 */
QToolButton#shapeCell:hover {{
    border-color: {accent_cyan};
}}
QToolButton#shapeCell:checked {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 {shape_cell_on_top}, stop:1 {shape_cell_on_bottom});
    border-color: {accent_cyan};
    color: {shape_on};
}}
QToolButton#shapeCell:disabled {{
    color: {dim_label};
    border-color: {dim_border_numeric};
    background: {dim_combo_face};
}}

/* ==================== 4. 页签条 ==================== */
QWidget#tabBar {{
    background: {raised_bar};
    border-bottom: 1px solid {border_tabbar};
}}
/* 页签用 QRadioButton：::indicator 天生就是那个圆点，选中互斥也自带。
   高度取 tab_content_h（= TAB_H - TAB_UNDERLINE_H）而不是 tab_h：QSS 的 min/max-height
   只约束内容盒，内容盒 30 + 下划线 2 才凑成 tabBar 固定的 32px。若直接取 tab_h，控件会长到
   34px，多出的两行——恰好就是选中态那条主题色下划线——会被固定高的父级 tabBar 裁掉。 */
QRadioButton#tabButton {{
    min-height: {tab_content_h}px; max-height: {tab_content_h}px;
    padding: 0 14px;
    spacing: 6px;
    border: none;
    border-bottom: {tab_underline_h}px solid rgba(0, 0, 0, 0);
    background: transparent;
    color: {tab_inactive};
    font-size: {fs_label}px;
    font-weight: 700;
}}
QRadioButton#tabButton:hover {{
    color: {tab_hover};
}}
QRadioButton#tabButton:checked {{
    color: {tab_active};
    border-bottom: {tab_underline_h}px solid {accent};
}}
QRadioButton#tabButton::indicator {{
    width: 5px; height: 5px;
    border: none;
    border-radius: 3px;
    background: {tab_dot_off};
    image: none;
}}
/* 选中态的圆点。伪元素 ::indicator 必须写在伪类 :checked 之前，顺序反了会出大事：
   Qt 的 QCss 只把「最后一个基本选择器里的第一个伪」当作子控件（Selector::pseudoElement()
   只看 pseudos.at(0)）。写成 :checked::indicator 时 pseudos.at(0) 是已知伪类 checked，
   indicator 就退化成一个「未知伪类」，整条选择器的状态掩码变成 0，匹配测试
   ((cssClass & state) == cssClass) 恒真——于是这里的 background 被刷到 QRadioButton
   控件本身、且选中与未选中一视同仁，页签整块变成实心青色药丸（并因为多一个伪类的
   特异性压过上面的 background: transparent）。本模板里所有 ::子控件:状态 的写法都必须
   是这个顺序（参见 QSlider::handle:horizontal:hover、QSpinBox::up-arrow:disabled 等）。 */
QRadioButton#tabButton::indicator:checked {{
    background: {accent};
}}

/* ==================== 5. 页签内容 ==================== */
QWidget#tabBody {{
    background: {panel_body};
}}
QLabel#groupCaption {{
    color: {text_caption};
    font-size: {fs_caption}px;
}}
QLabel#groupCaption:disabled {{
    color: {dim_caption};
}}
/* 分组标题右侧的横线，向右渐隐 */
QFrame#groupRule {{
    min-height: 1px; max-height: 1px;
    border: none;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                stop:0 {rule_line}, stop:1 rgba(0, 0, 0, 0));
}}
QLabel#rowLabel {{
    min-width: {label_w}px; max-width: {label_w}px;
    color: {text_label};
    font-size: {fs_label}px;
}}
QLabel#rowLabel:disabled {{
    color: {dim_label};
}}

/* ---- 滑杆 ---- */
QSlider#paramSlider {{
    min-height: {slider_hit_h}px; max-height: {slider_hit_h}px;
    background: transparent;
}}
QSlider#paramSlider::groove:horizontal {{
    height: 3px;
    border-radius: 2px;
    background: {slider_groove};
}}
QSlider#paramSlider::add-page:horizontal {{
    height: 3px;
    border-radius: 2px;
    background: {slider_groove};
}}
QSlider#paramSlider::sub-page:horizontal {{
    height: 3px;
    border-radius: 2px;
    background: {accent};
}}
QSlider#paramSlider::sub-page:horizontal:disabled {{
    background: {dim_fill};
}}
/* 10px 圆滑块骑在 3px 轨道上：负外边距把它撑出轨道并居中 */
QSlider#paramSlider::handle:horizontal {{
    width: 10px; height: 10px;
    margin: -4px 0;
    border: 1px solid {handle_border};
    border-radius: 5px;
    background: {handle_face};
}}
QSlider#paramSlider::handle:horizontal:hover {{
    border-color: {accent};
}}
QSlider#paramSlider::handle:horizontal:disabled {{
    background: {dim_handle};
    border-color: {dim_border_numeric};
}}

/* ---- 数值框 ---- */
QSpinBox#paramField, QDoubleSpinBox#paramField {{
    min-width: {field_w}px; max-width: {field_w}px;
    min-height: {row_content_h}px; max-height: {row_content_h}px;
    padding-right: 5px;
    border: 1px solid {border_numeric};
    border-radius: {radius_field}px;
    background: {inset_field};
    color: {text_value};
    font-size: {fs_label}px;
}}
QSpinBox#paramField:focus, QDoubleSpinBox#paramField:focus {{
    border-color: {accent};
}}
QSpinBox#paramField:disabled, QDoubleSpinBox#paramField:disabled {{
    color: {dim_value};
    border-color: {dim_border_numeric};
    background: {dim_inset};
}}
QSpinBox#paramField::up-button, QDoubleSpinBox#paramField::up-button {{
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: {stepper_w}px;
    height: 10px;
    border-left: 1px solid {border_numeric};
    border-bottom: 1px solid {stepper_divider};
    border-top-right-radius: {radius_field}px;
    background: transparent;
}}
QSpinBox#paramField::down-button, QDoubleSpinBox#paramField::down-button {{
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: {stepper_w}px;
    height: 10px;
    border-left: 1px solid {border_numeric};
    border-bottom-right-radius: {radius_field}px;
    background: transparent;
}}
QSpinBox#paramField::up-button:hover, QDoubleSpinBox#paramField::up-button:hover,
QSpinBox#paramField::down-button:hover, QDoubleSpinBox#paramField::down-button:hover {{
    background: {accent};
}}
QSpinBox#paramField::up-arrow, QDoubleSpinBox#paramField::up-arrow {{
    width: 0px; height: 0px;
    border-left: 3px solid rgba(0, 0, 0, 0);
    border-right: 3px solid rgba(0, 0, 0, 0);
    border-bottom: 4px solid {arrow_stepper};
}}
QSpinBox#paramField::down-arrow, QDoubleSpinBox#paramField::down-arrow {{
    width: 0px; height: 0px;
    border-left: 3px solid rgba(0, 0, 0, 0);
    border-right: 3px solid rgba(0, 0, 0, 0);
    border-top: 4px solid {arrow_stepper};
}}
QSpinBox#paramField::up-arrow:hover, QDoubleSpinBox#paramField::up-arrow:hover {{
    border-bottom-color: {arrow_stepper_hover};
}}
QSpinBox#paramField::down-arrow:hover, QDoubleSpinBox#paramField::down-arrow:hover {{
    border-top-color: {arrow_stepper_hover};
}}
QSpinBox#paramField::up-arrow:disabled, QDoubleSpinBox#paramField::up-arrow:disabled {{
    border-bottom-color: {dim_arrow};
}}
QSpinBox#paramField::down-arrow:disabled, QDoubleSpinBox#paramField::down-arrow:disabled {{
    border-top-color: {dim_arrow};
}}

/* ---- 参数下拉 ---- */
QComboBox#paramCombo {{
    min-width: {combo_w}px; max-width: {combo_w}px;
    min-height: {row_content_h}px; max-height: {row_content_h}px;
    padding-left: 7px;
    border: 1px solid {border_combo};
    border-radius: {radius_field}px;
    background: {combo_face};
    color: {text_combo};
    font-size: {fs_label}px;
}}
QComboBox#paramCombo:hover, QComboBox#paramCombo:focus {{
    border-color: {accent};
}}
QComboBox#paramCombo:disabled {{
    color: {dim_combo};
    border-color: {dim_border_combo};
    background: {dim_combo_face};
}}
QComboBox#paramCombo::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 16px;
    border: none;
    background: transparent;
}}
QComboBox#paramCombo::down-arrow {{
    width: 0px; height: 0px;
    border-left: 4px solid rgba(0, 0, 0, 0);
    border-right: 4px solid rgba(0, 0, 0, 0);
    border-top: 4px solid {arrow_combo};
}}
QComboBox#paramCombo::down-arrow:disabled {{
    border-top-color: {dim_arrow};
}}
/* 展开后的候选列表：Maya 默认样式在深色面板上偏亮，一并压下去 */
QComboBox#comboTarget QAbstractItemView, QComboBox#paramCombo QAbstractItemView {{
    border: 1px solid {border_combo};
    background: {inset_field};
    color: {text_combo};
    selection-background-color: {accent};
    selection-color: {text_on_primary};
    outline: none;
}}

/* ==================== 6. 脚注 ==================== */
QWidget#footer {{
    background: {raised_bar};
    border-top: 1px solid {border_footer};
}}
/* 烘焙按钮前的琥珀圆点（由 panel 放进按钮内的布局里） */
QLabel#bakeDot {{
    min-width: 6px; max-width: 6px;
    min-height: 6px; max-height: 6px;
    border-radius: 3px;
    background: {accent_bake};
}}
QPushButton#btnBake {{
    min-height: {footer_btn_h}px; max-height: {footer_btn_h}px;
    border: 1px solid {border_footer_btn};
    border-radius: {radius_button}px;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 {footer_btn_top}, stop:1 {footer_btn_bottom});
    color: {footer_text};
    font-size: {fs_bake}px;
    font-weight: 700;
}}
QPushButton#btnBake:hover {{
    border-color: {accent_bake};
    color: {text_white};
}}
QPushButton#btnBake:pressed {{
    background: {footer_btn_bottom};
}}
QPushButton#btnBake:disabled {{
    color: {dim_value};
    border-color: {dim_border_numeric};
    background: {dim_combo_face};
}}
QToolButton#btnReset {{
    min-width: {reset_w}px; max-width: {reset_w}px;
    min-height: {footer_btn_h}px; max-height: {footer_btn_h}px;
    border: 1px solid {border_reset};
    border-radius: {radius_button}px;
    background: {reset_face};
    color: {reset_glyph};
    font-size: {fs_title}px;
}}
QToolButton#btnReset:hover {{
    border-color: {accent_cyan};
    color: {accent_cyan};
}}
QToolButton#btnReset:disabled {{
    color: {dim_label};
    border-color: {dim_border_numeric};
}}

/* ==================== 滚动条 ==================== */
QScrollArea#tabScroll {{
    border: none;
    background: {panel_body};
}}
QScrollBar:vertical {{
    width: 8px;
    margin: 0;
    border: none;
    background: {panel_body};
}}
QScrollBar::handle:vertical {{
    min-height: 24px;
    border-radius: 4px;
    background: {border_field};
}}
QScrollBar::handle:vertical:hover {{
    background: {accent};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
    border: none;
    background: transparent;
}}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}
"""


def stylesheet(accent):
    """按当前页签主题色生成整块 QSS。

    accent 只渗进「跟着页签走」的位置（滑杆填充、滑块与聚焦描边、页签下划线与圆点），
    梯型选择器与脚注在页签之外，仍用固定的主青色/琥珀色。
    切页签时 panel 重新调一次本函数并 setStyleSheet 即可，不需要逐控件改色。
    """
    tokens = dict(COLORS)
    tokens.update(_GEOMETRY)
    tokens.update(_FONTS)
    tokens["font_family"] = FONT_FAMILY
    tokens["accent"] = accent
    return _QSS_TEMPLATE.format(**tokens)
