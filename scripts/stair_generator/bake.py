"""烘焙定型：活楼梯 -> 单 mesh + 四材质面组 + 四面选择集，一步可撤销"""
import maya.cmds as cmds

SUFFIX_ORDER = ("TreadShape", "RiserShape", "StringerShape", "RailShape")
SET_NAMES = ("stairTreadFaces", "stairRiserFaces", "stairStringerFaces", "stairRailFaces")


def is_stair(tf):
    """transform 是否为活的程序化楼梯（任一 shape 的 inMesh 来自 stairGenerator）"""
    for sh in cmds.listRelatives(tf, shapes=True, type="mesh") or []:
        if cmds.listConnections(sh + ".inMesh", type="stairGenerator"):
            return True
    return False


def find_stair_transform(sel=None):
    """从选择解析楼梯 transform（选中本体或其 shape 均可）"""
    for s in (sel or cmds.ls(selection=True) or []):
        tf = s
        if cmds.nodeType(s) == "mesh":
            parents = cmds.listRelatives(s, parent=True)
            tf = parents[0] if parents else s
        if cmds.objExists(tf) and cmds.nodeType(tf) == "transform" and is_stair(tf):
            return tf
    return None


def _ordered_shapes(tf):
    """按 踏板/踢面/侧梁/栏杆 固定顺序返回 shape（靠创建命令的命名后缀识别）"""
    shapes = cmds.listRelatives(tf, shapes=True, type="mesh") or []
    ordered = []
    for suf in SUFFIX_ORDER:
        match = [s for s in shapes if suf in s]
        if not match:
            raise RuntimeError("找不到 %s 后缀的 shape，%s 不是本插件创建的楼梯" % (suf, tf))
        ordered.append(match[0])
    return ordered


def bake(tf):
    """烘焙 tf，返回成品 mesh transform 名。整体在一个 undoChunk 内。"""
    cmds.undoInfo(openChunk=True, chunkName="stairBake")
    try:
        shapes = _ordered_shapes(tf)
        counts = [cmds.polyEvaluate(s, face=True) for s in shapes]
        dup = cmds.duplicate(tf, name=tf + "_bakeTmp")[0]
        dup_shapes = _ordered_shapes(dup)
        alive = [(s, c, n) for s, c, n in zip(dup_shapes, counts, SET_NAMES) if c > 0]
        baked = cmds.polyUnite([s for s, _, _ in alive],
                               constructionHistory=False, name="stairBaked1")[0]
        offset = 0
        for _, count, set_name in alive:
            cmds.sets("%s.f[%d:%d]" % (baked, offset, offset + count - 1),
                      name="%s_%s" % (set_name, baked))
            offset += count
        cmds.delete(tf)
        if cmds.objExists(dup):        # polyUnite(ch=False) 留下的空 transform
            cmds.delete(dup)
        cmds.select(baked, replace=True)
        return baked
    finally:
        cmds.undoInfo(closeChunk=True)
