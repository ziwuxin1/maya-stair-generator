"""stairGenerator 节点：读参数 -> 布局求解 -> 四路构件生成 -> 写四个输出 mesh"""
import maya.api.OpenMaya as om

from . import layout
from .mesh_buffer import MeshBuffer
from .params import PARAMS, StairParams, clamp_notes, clamp_params
from .parts import railings, risers, stringers, treads


class StairGeneratorNode(om.MPxNode):
    TYPE_NAME = "stairGenerator"
    # 测试段 TypeId（课程内部使用；公开分发需向 Autodesk 申请正式 ID 段）
    TYPE_ID = om.MTypeId(0x0007F001)

    OUTPUTS = ("outTreadMesh", "outRiserMesh", "outStringerMesh", "outRailMesh")
    BUILDERS = (treads.build, risers.build, stringers.build, railings.build)

    a_inputs = {}      # attr 名 -> MObject（initialize 填充）
    a_outputs = {}     # 输出名 -> MObject

    def __init__(self):
        super().__init__()
        self._last_notes = []      # 上次已告警的钳制说明，用于去重

    @staticmethod
    def creator():
        return StairGeneratorNode()

    @staticmethod
    def initialize():
        cls = StairGeneratorNode
        defaults = StairParams()
        for spec in PARAMS:
            name = spec["attr"]
            dv = getattr(defaults, spec["field"])
            if spec["kind"] == "enum":
                fn = om.MFnEnumAttribute()
                attr = fn.create(name, name, dv)
                for i, opt in enumerate(spec["options"]):
                    fn.addField(opt, i)
            else:
                fn = om.MFnNumericAttribute()
                ntype = om.MFnNumericData.kInt if spec["kind"] == "int" else om.MFnNumericData.kFloat
                attr = fn.create(name, name, ntype, dv)
                fn.setMin(spec["min"])          # 防线 1：Channel Box 拖不出非法值
                fn.setMax(spec["max"])
            fn.keyable = True
            cls.a_inputs[name] = attr
            cls.addAttribute(attr)
        t_fn = om.MFnTypedAttribute()
        for out in cls.OUTPUTS:
            attr = t_fn.create(out, out, om.MFnData.kMesh)
            t_fn.writable = False
            t_fn.storable = False
            cls.a_outputs[out] = attr
            cls.addAttribute(attr)
        for in_attr in cls.a_inputs.values():
            for out_attr in cls.a_outputs.values():
                cls.attributeAffects(in_attr, out_attr)

    def compute(self, plug, data):
        if plug.attribute() not in self.a_outputs.values():
            return
        try:
            p = self._read_params(data)              # 内含防线 2：clamp_params
            elements = layout.solve(p)
            bufs = []                                # 四路先全部构建完才动输出：任一路失败则一个输出都不写
            for builder in self.BUILDERS:
                buf = MeshBuffer()
                builder(elements, p, buf)
                bufs.append(buf)
            for out_name, buf in zip(self.OUTPUTS, bufs):
                self._write_mesh(data, self.a_outputs[out_name], buf, p.smooth_angle)
            for out_name in self.OUTPUTS:            # 四路一次算全，全部标净
                data.setClean(om.MPlug(self.thisMObject(), self.a_outputs[out_name]))
        except Exception as exc:                     # 防线 3：报错不崩溃，保留上次输出
            om.MGlobal.displayError("stairGenerator 重建失败: %s" % exc)

    def _read_params(self, data):
        kwargs = {}
        for spec in PARAMS:
            handle = data.inputValue(self.a_inputs[spec["attr"]])
            if spec["kind"] == "enum":
                v = handle.asShort()
            elif spec["kind"] == "int":
                v = handle.asInt()
            else:
                v = handle.asFloat()
            kwargs[spec["field"]] = v
        raw = StairParams(**kwargs)
        notes = clamp_notes(raw)
        if notes != self._last_notes:                # DG 每次刷新都会 compute，同样的告警只报一次
            for note in notes:
                om.MGlobal.displayWarning("stairGenerator: " + note)
            self._last_notes = notes
        return clamp_params(raw)

    @staticmethod
    def _write_mesh(data, attr, buf, smooth_angle):
        mesh_data = om.MFnMeshData().create()
        fn = om.MFnMesh()
        if buf.points:
            pts = om.MPointArray([om.MPoint(*pt) for pt in buf.points])
            fn.create(pts, buf.face_counts, buf.face_connects, parent=mesh_data)
            fn.setUVs(buf.us, buf.vs)
            fn.assignUVs(buf.face_counts, buf.uv_ids)
            # MFnMesh.create 默认把所有边设为软边：实测生成的踏板 144 条边全是软边，
            # 而 Maya 自建 polyCube 是全硬边。这里按面法线夹角整体重刷一遍软硬边。
            soft = buf.edge_smoothing(smooth_angle)
            ids, flags = [], []
            for i in range(fn.numEdges):
                vi, vj = fn.getEdgeVertices(i)
                ids.append(i)
                flags.append(soft.get(frozenset((vi, vj)), False))
            fn.setEdgeSmoothings(ids, flags)      # 逐条 setEdgeSmoothing 会慢一个量级
            fn.cleanupEdgeSmoothing()             # 批量设置后必须调用，否则法线不刷新
        else:
            # 空面组（如 railSide=None）：空 mesh。Maya 2026.3 上已实测：
            # 该调用接受空数组，cmds.polyEvaluate 返回整数 0。
            fn.create(om.MPointArray(), [], [], parent=mesh_data)
        data.outputValue(attr).setMObject(mesh_data)
