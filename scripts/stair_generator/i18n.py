"""界面文案翻译表：中文原文即翻译键。

拆成独立模块的理由与 theme.py 一样 —— 不 import 任何 Qt / Maya 符号，
翻译表的完整性因此能被 pytest 直接盯住（见 tests/test_i18n.py），
不开 Maya 也能发现「新加了一个参数却忘了配英文」。

为什么拿中文原文当键，而不是另起一套符号 id：
  * PARAMS 的 22 条 label、3 个页签标题、6 个分组标题、全部枚举选项两两互不相同，
    本身就是一组唯一键；再造一套 id 只是多一层要靠人工对齐的映射。
  * 键即中文显示文本，zh 分支根本不用查表；漏译时英文面板上冒出的那条中文，
    自己就是回来补条目的钥匙。

两个方向刚好相反，别搞混：
  * tr()        中文原文 -> 英文。面板里写死的中文文案全走这里。
  * tr_option() 英文枚举令牌 -> 中文。PARAMS 的 options 同时是 Maya 属性的枚举名，
    动不得，所以它们天生是英文，需要翻的反而是中文方向。

不属于本模块的职责：params.clamp_notes() 那几条钳制提示不翻译。它们由节点层经
MGlobal.displayWarning 发出，属于 DG 层诊断而非面板文案；要翻就得把语言一路穿进节点，
代价远大于收益，故一律保持中文。
"""

LANGS = ("zh", "en")
DEFAULT_LANG = "zh"

# 面板固定文案 + 运行时消息：这些中文写死在 ui/panel.py 里，没法从 PARAMS / PANEL_TABS 现算，
# 所以在这里列一份清单交给测试当期望键集 —— 新增一条文案就往这里加一条，别只加进 TEXT。
CHROME = (
    # 标题栏与操作行
    "楼梯生成器",                     # 窗口标题 + titleText
    "创建楼梯",                       # btnCreate
    "梯型",                           # sectionCaption（与 stairType 的 label 同字，共用一条翻译）
    # 梯型选择器的四个格子（PARAMS 里的 options 是英文令牌，格子上显示的是这四条中文）
    "直行",
    "L型",
    "U型",
    "螺旋",
    # 脚注
    "烘焙定型",                       # btnBake，同时也是烘焙确认框的标题
    "恢复全部参数默认值",             # btnReset 的 tooltip
    "切换界面语言",                   # langToggle 的 tooltip
    # 运行时消息（cmds.warning / QMessageBox），带 %s 的必须原样保留占位符
    "目标节点不存在，已刷新列表",
    "目标不是活的程序化楼梯，无法烘焙",
    "烘焙失败：%s",
    "烘焙后「%s」将变成静态模型，参数不可再调整。\n确定继续吗？",
)

# 中文原文 -> 英文。覆盖 PARAMS 全部 label、PANEL_TABS 的页签与分组标题，以及 CHROME。
TEXT = {
    # ---------- 参数标签（PARAMS[i]["label"]）----------
    "梯型": "Stair Type",
    "台阶数": "Steps",
    "层高": "Floor Height",
    "梯宽": "Stair Width",
    "进深": "Tread Depth",
    "踏板厚": "Tread Thickness",
    "侧梁样式": "Stringer Style",
    "侧梁厚": "Stringer Width",       # 属性名就是 stringerWidth，跟通道盒保持一致
    "栏杆位置": "Railing Side",
    "扶手高": "Rail Height",
    "立柱间距": "Post Spacing",
    "立柱宽": "Post Width",
    "扶手半径": "Rail Radius",
    "平台位置": "Landing At",
    "转折方向": "Turn Direction",
    "U型间隙": "U Gap",
    "软硬边阈值": "Smooth Angle",
    "台阶数来源": "Step Mode",
    "目标踏步高": "Target Riser",
    "中心半径": "Center Radius",
    "总转角": "Sweep Angle",
    "层数": "Floors",

    # ---------- 页签标题（PANEL_TABS）----------
    "主体": "Main",
    "结构": "Structure",
    "形态": "Shape",

    # ---------- 分组标题（PANEL_TABS 内层）----------
    "尺寸": "Dimensions",
    "踏步": "Steps",                  # 与「台阶数」同译：一个是分组头，一个是行标签，不会同时歧义
    "侧梁": "Stringers",
    "栏杆": "Railings",
    "转折": "Turn",
    "螺旋": "Spiral",                 # 同时也是梯型选择器第四格的标签

    # ---------- 梯型选择器格子 ----------
    "直行": "Straight",
    "L型": "L-Shape",
    "U型": "U-Shape",

    # ---------- 面板固定文案 ----------
    "楼梯生成器": "Stair Generator",
    "创建楼梯": "Create Stair",
    "烘焙定型": "Bake to Mesh",
    "恢复全部参数默认值": "Reset all parameters to defaults",
    "切换界面语言": "Switch panel language",

    # ---------- 运行时消息 ----------
    # %s 必须一个不少地带过来：报错路径上「文案 % e」少了占位符会再抛 TypeError，
    # 把真正的异常盖掉，比漏译难查得多。
    "目标节点不存在，已刷新列表": "Target node no longer exists; the list has been refreshed.",
    "目标不是活的程序化楼梯，无法烘焙": "Target is not a live procedural stair and cannot be baked.",
    "烘焙失败：%s": "Bake failed: %s",
    "烘焙后「%s」将变成静态模型，参数不可再调整。\n确定继续吗？":
        'Baking turns "%s" into a static mesh; its parameters can no longer be adjusted.\nContinue?',
}

# 英文枚举令牌 -> 中文。键取自 PARAMS 各 enum 条目的 options，顺序即枚举值。
# 注意 Left / Right 同时被 栏杆位置 与 转折方向 使用，这里按令牌收键，两处只能共用一个译法。
OPTION_ZH = {
    # stairType
    "Straight": "直行",
    "L": "L型",
    "U": "U型",
    "Spiral": "螺旋",
    # stringerStyle
    "Closed": "封闭",
    "Sawtooth": "锯齿",
    # railSide（None 是「不要栏杆」，不是「空值」）
    "None": "无",
    "Left": "左",
    "Right": "右",
    "Both": "两侧",
    # stepMode
    "ByCount": "按数量",
    "ByRiser": "按踏步高",
}


def tr(text, lang=DEFAULT_LANG):
    """中文原文 -> 目标语言。

    lang="zh" 原样返回（键即中文，不用查表）；"en" 查 TEXT，查不到就退回原文 ——
    漏译只是「这条没翻译」，绝不该在用户点按钮时抛 KeyError 把槽函数打断。
    """
    if lang == "en":
        return TEXT.get(text, text)
    return text


def tr_option(token, lang=DEFAULT_LANG):
    """英文枚举令牌 -> 目标语言，方向与 tr() 相反。

    令牌本身就是英文（且是 Maya 属性的枚举名），所以 "en" 原样返回，
    只有 "zh" 需要查 OPTION_ZH；同样查不到就退回令牌本身。
    """
    if lang == "zh":
        return OPTION_ZH.get(token, token)
    return token
