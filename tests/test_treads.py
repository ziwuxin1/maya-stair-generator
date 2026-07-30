from stair_generator.layout import solve
from stair_generator.mesh_buffer import MeshBuffer
from stair_generator.params import StairParams, L_SHAPE, clamp_params
from stair_generator.parts import treads


def test_straight_treads():
    p = StairParams()
    buf = MeshBuffer()
    treads.build(solve(p), p, buf)
    assert buf.face_count == 12 * 6
    assert (-60.0, 240.0, 360.0) in buf.points        # 末阶顶面角点


def test_l_treads_and_landing():
    p = clamp_params(StairParams(stair_type=L_SHAPE))
    buf = MeshBuffer()
    treads.build(solve(p), p, buf)
    assert buf.face_count == 12 * 6                    # 5 + 6 踏板 + 1 平台板
    assert (60.0, 120.0, 270.0) in buf.points          # 平台板顶面角点
