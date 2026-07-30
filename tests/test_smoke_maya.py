"""mayapy 冒烟测试（不走 pytest）：
"C:\\Program Files\\Autodesk\\Maya2026\\bin\\mayapy.exe" tests\\test_smoke_maya.py
覆盖：加载 -> 创建 -> 改参面数断言 -> 三梯型/两侧梁/栏杆开关 -> 烘焙面组断言 -> undo。"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import maya.standalone
maya.standalone.initialize(name="python")
import maya.cmds as cmds

cmds.loadPlugin(os.path.join(ROOT, "plug-ins", "stairGeneratorPlugin.py"))
# MPxCommand.setResult 走字符串数组通道，故命令返回单元素列表
# （与 cmds.polyCube / cmds.duplicate 等创建命令的返回约定一致）
tf = cmds.stairGenCreate()[0]
gen = tf + "Generator"
assert tf == "stair1", tf


def faces(suffix):
    return cmds.polyEvaluate(tf + suffix, face=True)


# 直梯默认（n=12, 封闭侧板, 双侧栏杆）
assert faces("TreadShape") == 72, faces("TreadShape")
assert faces("RiserShape") == 72
assert faces("StringerShape") == 12
posts = math.ceil(12 * 30.0 / 50.0) + 1                    # 9 根/侧
assert faces("RailShape") == (1 + posts) * 6 * 2            # 120

# 改台阶数实时重建
cmds.setAttr(gen + ".stepCount", 20)
assert faces("TreadShape") == 120
cmds.setAttr(gen + ".stepCount", 12)

# 锯齿侧梁
cmds.setAttr(gen + ".stringerStyle", 1)
# 每侧一个实心棱柱：2 端盖 + (2n+2) 侧面 = 2n+4 面
assert faces("StringerShape") == (2 * 12 + 4) * 2           # 56
cmds.setAttr(gen + ".stringerStyle", 0)

# L 型 / U 型
cmds.setAttr(gen + ".stairType", 1)
assert faces("TreadShape") == 12 * 6                        # 5+6 踏板 + 平台板
cmds.setAttr(gen + ".stairType", 2)
assert faces("TreadShape") == 12 * 6

# 栏杆开关（空面组输出）
cmds.setAttr(gen + ".railSide", 0)
assert faces("RailShape") == 0
cmds.setAttr(gen + ".railSide", 3)

# 面板的目标解析（回归：listConnections 对 DAG 默认回 transform，
# 漏了 shapes=True 会先拿到 transform 再求父级而得到 None，烘焙按钮静默失效）
from stair_generator.ui import panel
assert panel._transform_of(gen) == tf, panel._transform_of(gen)

# 烘焙：单 mesh + 面组 + 选择集
cmds.setAttr(gen + ".stairType", 0)
from stair_generator import bake

assert bake.is_stair(tf)
baked = bake.bake(tf)
assert cmds.polyEvaluate(baked, face=True) == 72 + 72 + 12 + 120
face_sets = [s for s in cmds.ls(sets=True) if "Faces_" in s]
assert len(face_sets) == 4, face_sets
assert not cmds.objExists(tf)

# undo 烘焙可回到活楼梯
cmds.undo()
assert cmds.objExists(tf) and cmds.objExists(gen)

print("SMOKE OK")
