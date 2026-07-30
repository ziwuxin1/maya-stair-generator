"""stairGenCreate 命令：建 transform + 四 shape + 生成节点，连线并指材质。支持 undo/redo。
材质创建/指定不入命令 undo（共享资产，残留无害；shape 删除时 Maya 自动清理 SG 成员）。"""
import maya.api.OpenMaya as om
import maya.cmds as cmds

from . import materials
from .node import StairGeneratorNode

maya_useNewAPI = True

SHAPE_SUFFIXES = ("TreadShape", "RiserShape", "StringerShape", "RailShape")


def _unique_base(prefix="stair"):
    i = 1
    while cmds.objExists("%s%d" % (prefix, i)) or cmds.objExists("%s%dGenerator" % (prefix, i)):
        i += 1
    return "%s%d" % (prefix, i)


class StairGenCreateCmd(om.MPxCommand):
    NAME = "stairGenCreate"

    def __init__(self):
        super().__init__()
        self._dag = None
        self._dg = None
        self._shape_names = []
        self._base = ""

    @staticmethod
    def creator():
        return StairGenCreateCmd()

    def isUndoable(self):
        return True

    def doIt(self, args):
        self._base = _unique_base()
        self._dag = om.MDagModifier()
        tf = self._dag.createNode("transform")
        self._dag.renameNode(tf, self._base)
        shapes = []
        for suffix in SHAPE_SUFFIXES:
            sh = self._dag.createNode("mesh", tf)
            self._dag.renameNode(sh, self._base + suffix)
            shapes.append(sh)
        self._dag.doIt()

        self._dg = om.MDGModifier()
        gen = self._dg.createNode(StairGeneratorNode.TYPE_NAME)
        self._dg.renameNode(gen, self._base + "Generator")
        for sh, out in zip(shapes, StairGeneratorNode.OUTPUTS):
            in_mesh = om.MFnDagNode(sh).attribute("inMesh")
            self._dg.connect(gen, StairGeneratorNode.a_outputs[out], sh, in_mesh)
        self._dg.doIt()

        self._shape_names = [self._base + s for s in SHAPE_SUFFIXES]
        self._assign_materials()
        cmds.select(self._base, replace=True)
        self.setResult(self._base)

    def redoIt(self):
        self._dag.doIt()
        self._dg.doIt()
        self._assign_materials()
        cmds.select(self._base, replace=True)

    def undoIt(self):
        self._dg.undoIt()
        self._dag.undoIt()

    def _assign_materials(self):
        sgs = materials.ensure_materials()
        for shape, sg in zip(self._shape_names, sgs):
            materials.assign(shape, sg)
