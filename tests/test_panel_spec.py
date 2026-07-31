"""面板契约测试：PANEL_TABS 参数覆盖 + theme 主题表，全部是纯 Python 不变量。

这一层守的是"表"而不是"控件"——PANEL_TABS 漏参数、主题色两处写歪、QSS 模板占位符没替换掉，
在 Maya 里都只表现为"某个参数点不到 / 某块颜色不对"，很难查。放到纯 Python 里就是秒级红灯。
theme 必须能在没有 Qt 的环境下 import，这也是把它单独拆出来的全部意义。
"""
import ast
import inspect
import re
from collections import Counter

from stair_generator.params import PANEL_TABS, PARAMS
from stair_generator.ui import theme

# 梯型由顶部的梯型选择器承担，不进页签，所以它是唯一允许缺席 PANEL_TABS 的参数
SHAPE_SELECTOR_ATTR = "stairType"


def _flatten_tab_attrs():
    """展平 PANEL_TABS，按出现顺序返回所有属性名（含重复，供重复检测用）"""
    return [attr
            for _title, _accent, groups in PANEL_TABS
            for _group_title, attrs in groups
            for attr in attrs]


def test_every_param_appears_exactly_once():
    # PANEL_TABS 必须不重不漏地覆盖除 stairType 外的每一个参数
    listed = _flatten_tab_attrs()
    expected = {spec["attr"] for spec in PARAMS} - {SHAPE_SELECTOR_ATTR}

    dupes = sorted(a for a, n in Counter(listed).items() if n > 1)
    assert not dupes, "PANEL_TABS 中重复出现的参数: %s" % ", ".join(dupes)

    missing = sorted(expected - set(listed))
    assert not missing, "PANEL_TABS 漏掉的参数: %s" % ", ".join(missing)

    unknown = sorted(set(listed) - expected)
    assert not unknown, "PANEL_TABS 中 PARAMS 里不存在（或不该收录）的参数: %s" % ", ".join(unknown)

    assert SHAPE_SELECTOR_ATTR not in listed, "梯型应由梯型选择器承担，不该出现在页签里"


def test_tab_accents_match_theme():
    # 页签主题色有两份来源（PANEL_TABS 与 theme.ACCENTS），必须逐字一致
    assert set(theme.ACCENTS) == {title for title, _accent, _groups in PANEL_TABS}
    for title, accent, _groups in PANEL_TABS:
        assert accent == theme.ACCENTS[title], \
            "页签 %s 的主题色 %s 与 theme.ACCENTS 的 %s 不一致" % (title, accent, theme.ACCENTS[title])


def test_stylesheet_substitutes_accent():
    # 主题色要真正被代入 QSS，且模板里的 {accent} 不能残留
    qss = theme.stylesheet("#8FC06A")
    assert isinstance(qss, str)
    assert "#8FC06A" in qss
    assert "{accent}" not in qss
    # 换一个主题色，产出必须不同，否则说明代入的位置根本没生效
    assert theme.stylesheet("#4FD3EA") != qss


def test_stylesheet_has_no_unresolved_placeholders():
    # 检查 .format() 有没有漏替换：合法 QSS 的花括号后面跟的是属性声明或空白，
    # 不会出现 "{某个全小写下划线的令牌名}" 这种形状；同时 "{{" 只可能是模板转义没处理干净。
    qss = theme.stylesheet(theme.ACCENTS["主体"])
    assert "{{" not in qss and "}}" not in qss, "QSS 中残留了模板转义的双花括号"

    known = set(theme.COLORS) | {"accent"}
    leftovers = sorted(set(re.findall(r"\{([a-z_]+)\}", qss)) & known)
    assert not leftovers, "QSS 中残留未替换的占位符: %s" % ", ".join(leftovers)


def test_geometry_constants():
    # 几何常量是设计稿量出来的，改动必须是有意识的。
    # 行高与三列宽度已按 FONT_SCALE=1.2 放大：设计稿的 9.5~13px 是网页尺寸，
    # 落到 Maya 面板上中文看不清，字号放大后这几列不跟着放会把文字裁掉。
    assert theme.PANEL_WIDTH == 400
    assert theme.SHAPE_CELL_H == 46
    assert theme.ROW_H == 26          # 设计稿 22，放大字号后加高
    assert theme.LABEL_W == 100       # 设计稿 78；英文标签更长，Tread Thickness 实测需 95px
    assert theme.FIELD_W == 80        # 设计稿 68
    assert theme.COMBO_W == 128       # 设计稿 118


def test_version_is_three_part_semver():
    """版本号单一真源，格式 X.Y.Z，每次更新递增最后一位"""
    import re

    import stair_generator

    assert re.fullmatch(r"\d+\.\d+\.\d+", stair_generator.__version__), \
        stair_generator.__version__


def test_font_family_is_yahei():
    """字族钉成微软雅黑，末尾保留 sans-serif 兜底"""
    assert "Microsoft YaHei" in theme.FONT_FAMILY
    assert theme.FONT_FAMILY.rstrip().endswith("sans-serif")
    assert "{font_family}" not in theme.stylesheet("#4FD3EA")


def test_font_sizes_scale_together():
    """字号全部从 FONT_SCALE 派生，调一个数就整体缩放"""
    assert theme.FONT_SCALE > 1.0
    assert theme._fs(10) == round(10 * theme.FONT_SCALE)
    sizes = theme._FONTS
    assert sizes["fs_caption"] < sizes["fs_label"] < sizes["fs_title"]
    # QSS 只接受整数 px
    assert all(isinstance(v, int) for v in sizes.values())


def test_glow_appends_alpha():
    # 辉光 = 主题色 + 33% alpha 后缀，拼出来的仍是合法的 #RRGGBBAA
    assert theme.glow("#4FD3EA") == "#4FD3EA55"


def test_theme_module_imports_no_qt():
    # theme 拆出来就是为了能在没有 Qt / Maya 的环境里跑单测，源码里不许出现这类 import
    forbidden = ("PySide", "PyQt", "shiboken", "maya")
    tree = ast.parse(inspect.getsource(theme))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        else:
            continue
        for name in names:
            assert not any(name.split(".")[0].startswith(f) for f in forbidden), \
                "theme.py 不应 import %s" % name
