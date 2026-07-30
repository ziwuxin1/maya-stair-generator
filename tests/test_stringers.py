from stair_generator.layout import solve
from stair_generator.mesh_buffer import MeshBuffer
from stair_generator.params import StairParams, L_SHAPE, SAWTOOTH, clamp_params
from stair_generator.parts import stringers


def test_straight_closed():
    p = StairParams()
    buf = MeshBuffer()
    stringers.build(solve(p), p, buf)
    assert buf.face_count == 2 * 6                     # 两块侧板
    assert (60.0, 20.0, 0.0) in buf.points             # 右板前端顶
    assert (60.0, -5.0, 0.0) in buf.points             # 右板前端底（-t）
    assert (60.0, 260.0, 360.0) in buf.points          # 后端顶 (n+1)h=260


def test_straight_sawtooth():
    p = StairParams(stringer_style=SAWTOOTH)
    buf = MeshBuffer()
    stringers.build(solve(p), p, buf)
    assert buf.face_count == 12 * 2 * 6                # 每阶每侧一块
    assert (60.0, 15.0, 30.0) in buf.points            # 首块顶后角 (h-t)


def test_l_closed_with_landing_beams():
    p = clamp_params(StairParams(stair_type=L_SHAPE))
    buf = MeshBuffer()
    stringers.build(solve(p), p, buf)
    assert buf.face_count == (2 + 2 + 2) * 6           # 两跑各 2 板 + 平台 2 梁
