"""四个共享分色材质：存在即复用，多楼梯实例共用"""
import maya.cmds as cmds

MATERIALS = (
    ("MAT_stairTread", (0.55, 0.35, 0.18)),      # 木色
    ("MAT_stairRiser", (0.75, 0.75, 0.72)),      # 浅灰
    ("MAT_stairStringer", (0.28, 0.28, 0.30)),   # 深灰
    ("MAT_stairRail", (0.35, 0.45, 0.55)),       # 金属蓝灰
)


def ensure_materials():
    """确保四材质与 SG 存在，返回 [shadingGroup, ...]（顺序同 MATERIALS）"""
    sgs = []
    for name, color in MATERIALS:
        sg = name + "SG"
        if not cmds.objExists(name):
            cmds.shadingNode("standardSurface", asShader=True, name=name)
            cmds.setAttr(name + ".baseColor", *color, type="double3")
        if not cmds.objExists(sg):
            cmds.sets(name=sg, renderable=True, noSurfaceShader=True, empty=True)
            cmds.connectAttr(name + ".outColor", sg + ".surfaceShader", force=True)
        sgs.append(sg)
    return sgs


def assign(shape, sg):
    cmds.sets(shape, edit=True, forceElement=sg)
