"""i18n 契约测试：中文原文即翻译键，漏译必须在 pytest 里当场红灯。

这一层守的是"翻译表的完整性"而不是"界面长什么样"。漏一条翻译在 Maya 里只表现为
英文面板上突然冒出一个中文标签——不报错、不崩溃，肉眼扫一遍还很容易看漏。
所以期望键集一律从 PARAMS / PANEL_TABS / i18n.CHROME 现算，绝不手抄一份清单：
日后新增一个参数却忘了配英文，红灯会直接把那条中文原文打印出来。

i18n 与 theme 同理，必须能在没有 Qt / Maya 的环境里 import，这是把它单独拆出来的全部意义。
"""
import ast
import inspect

from stair_generator import i18n
from stair_generator.params import PANEL_TABS, PARAMS


def _param_labels():
    """全部参数标签（含梯型——它虽不进页签，但选择器上方的小标题要用）"""
    return {spec["label"] for spec in PARAMS}


def _tab_titles():
    return {title for title, _accent, _groups in PANEL_TABS}


def _group_titles():
    return {gtitle
            for _title, _accent, groups in PANEL_TABS
            for gtitle, _attrs in groups}


def _enum_options():
    """全部枚举选项英文令牌。注意 Left / Right 同时属于 栏杆位置 与 转折方向，
    OPTION_ZH 按令牌收键，这两处只能共用同一个中文译法。"""
    return {opt
            for spec in PARAMS
            if spec["kind"] == "enum"
            for opt in spec["options"]}


def _expected_text_keys():
    """面板上一切会被用户看见的中文原文 = 参数标签 + 页签标题 + 分组标题 + 面板固定文案"""
    return _param_labels() | _tab_titles() | _group_titles() | set(i18n.CHROME)


def test_every_panel_string_has_english():
    # 漏译点名到具体那条中文，新增参数时红灯直接指向它自己
    missing = sorted(_expected_text_keys() - set(i18n.TEXT))
    assert not missing, "i18n.TEXT 缺少英文翻译的中文原文: %s" % "、".join(missing)


def test_no_english_value_is_empty_or_equal_to_key():
    # 值与键逐字相同 = 有人把中文原样复制过去顶包，等于没翻译
    bad_type = sorted(k for k, v in i18n.TEXT.items() if not isinstance(v, str))
    assert not bad_type, "i18n.TEXT 的英文值必须是字符串: %s" % "、".join(bad_type)

    empty = sorted(k for k, v in i18n.TEXT.items() if not v.strip())
    assert not empty, "i18n.TEXT 的英文值为空: %s" % "、".join(empty)

    untranslated = sorted(k for k, v in i18n.TEXT.items() if v == k)
    assert not untranslated, "i18n.TEXT 的英文值与中文原文相同（漏译）: %s" % "、".join(untranslated)


def test_every_enum_option_has_chinese():
    # PARAMS 里的选项本就是英文，中文方向靠 OPTION_ZH 补齐
    missing = sorted(_enum_options() - set(i18n.OPTION_ZH))
    assert not missing, "i18n.OPTION_ZH 缺少中文译法的枚举选项: %s" % "、".join(missing)

    bad = sorted(k for k, v in i18n.OPTION_ZH.items()
                 if not isinstance(v, str) or not v.strip())
    assert not bad, "i18n.OPTION_ZH 的中文值为空或不是字符串: %s" % "、".join(bad)


def test_tr_zh_is_identity():
    # 中文原文就是键，zh 分支不查表、原样返回；这一条塌了整个面板会变成空标签
    for key in sorted(i18n.TEXT):
        assert i18n.tr(key, "zh") == key, "tr(%r, 'zh') 应原样返回" % key


def test_tr_falls_back_for_unknown():
    # 漏译只是"没翻译"，不该在用户点按钮时抛 KeyError 把槽函数打断
    assert i18n.tr("这串没翻译", "en") == "这串没翻译"
    assert i18n.tr("这串没翻译", "zh") == "这串没翻译"


def test_tr_translates_known_key():
    # 反过来也要真查表：en 分支必须给出与原文不同的英文，否则 tr 等于摆设
    sample = sorted(_param_labels() & set(i18n.TEXT))[0]
    assert i18n.tr(sample, "en") == i18n.TEXT[sample]
    assert i18n.tr(sample, "en") != sample


def test_tr_option_both_directions():
    # 选项方向与 tr 相反：表里存的是英文令牌，zh 才需要查表
    zh = i18n.tr_option("Straight", "zh")
    assert any("一" <= ch <= "鿿" for ch in zh), \
        "tr_option('Straight', 'zh') 应返回中文，实际是 %r" % zh
    assert i18n.tr_option("Straight", "en") == "Straight"

    for token in sorted(_enum_options()):
        assert i18n.tr_option(token, "en") == token, "英文方向应原样返回 %r" % token
        assert i18n.tr_option(token, "zh") == i18n.OPTION_ZH[token]


def test_tr_option_falls_back_for_unknown():
    # 同 tr：日后新增梯型而忘了配中文，显示英文令牌即可，不许崩
    assert i18n.tr_option("Helical", "zh") == "Helical"
    assert i18n.tr_option("Helical", "en") == "Helical"


def test_format_placeholders_survive_translation():
    # 带 %s 的运行时消息（如"烘焙失败：%s"）翻译时必须原样保留占位符，
    # 否则 "文案 % e" 会在报错路径上再抛一个 TypeError，把真正的异常盖掉
    for key, value in sorted(i18n.TEXT.items()):
        assert key.count("%s") == value.count("%s"), \
            "翻译丢失或多出 %%s 占位符: %r -> %r" % (key, value)


def test_langs_and_default():
    assert i18n.LANGS == ("zh", "en")
    assert i18n.DEFAULT_LANG == "zh"
    assert i18n.DEFAULT_LANG in i18n.LANGS


def test_chrome_entries_are_nonempty_strings():
    # CHROME 是 i18n 自报的"面板固定文案 + 运行时消息"清单，测试拿它当期望键集，
    # 它自己先得是一串像样的中文原文
    assert i18n.CHROME, "i18n.CHROME 不能为空"
    bad = [repr(s) for s in i18n.CHROME if not isinstance(s, str) or not s.strip()]
    assert not bad, "i18n.CHROME 中存在空项或非字符串: %s" % "、".join(bad)
    assert len(set(i18n.CHROME)) == len(tuple(i18n.CHROME)), "i18n.CHROME 中有重复项"


def test_i18n_module_imports_no_qt_or_maya():
    # i18n 拆出来就是为了能在没有 Qt / Maya 的环境里跑单测，源码里不许出现这类 import
    forbidden = ("PySide", "PyQt", "shiboken", "maya")
    tree = ast.parse(inspect.getsource(i18n))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [node.module or ""]
        else:
            continue
        for name in names:
            assert not any(name.split(".")[0].startswith(f) for f in forbidden), \
                "i18n.py 不应 import %s" % name
