from stair_generator.layout import solve
from stair_generator.mesh_buffer import MeshBuffer
from stair_generator.params import StairParams, L_SHAPE, SAWTOOTH, SPIRAL, clamp_params
from stair_generator.parts import stringers


def test_straight_closed():
    p = StairParams()
    buf = MeshBuffer()
    stringers.build(solve(p), p, buf)
    assert buf.face_count == 2 * 6                     # 两块侧板
    assert (60.0, 20.0, 0.0) in buf.points             # 右板前端顶
    assert (60.0, -5.0, 0.0) in buf.points             # 右板前端底（-t）
    assert (60.0, 260.0, 360.0) in buf.points          # 后端顶 (n+1)h=260


def test_straight_sawtooth_is_one_prism_per_side():
    p = StairParams(stringer_style=SAWTOOTH)
    buf = MeshBuffer()
    stringers.build(solve(p), p, buf)
    # 每侧一个实心棱柱：截面 2n+2 点 -> 2 端盖 + (2n+2) 侧面 = 2n+4 面
    assert buf.face_count == (2 * 12 + 4) * 2
    assert len(buf.points) == (2 * 12 + 2) * 2 * 2     # 每侧两端盖各一份截面
    assert (60.0, 15.0, 0.0) in buf.points             # 顶前角 (h-t)


def test_sawtooth_profile_endpoints():
    from stair_generator.parts.stringers import sawtooth_profile
    p = StairParams(stringer_style=SAWTOOTH)           # h=20, d=30, t=5
    prof = sawtooth_profile(12, p)
    assert len(prof) == 2 * 12 + 2
    assert prof[0] == (0.0, -25.0)                     # 底前 -t-h
    assert prof[1] == (360.0, 215.0)                   # 底后 (n-1)h-t
    assert prof[2] == (360.0, 235.0)                   # 顶后 n*h-t
    assert prof[-1] == (0.0, 15.0)                     # 顶前 h-t


def test_l_closed_with_landing_beams():
    p = clamp_params(StairParams(stair_type=L_SHAPE))
    buf = MeshBuffer()
    stringers.build(solve(p), p, buf)
    assert buf.face_count == (2 + 2 + 2) * 6           # 两跑各 2 板 + 平台 2 梁


def test_spiral_centre_column():
    p = StairParams(stair_type=SPIRAL)
    buf = MeshBuffer()
    stringers.build(solve(p), p, buf)
    assert buf.face_count == 24 + 2                    # 24 段柱面 + 上下端盖
    assert len(buf.points) == 24 * 2                   # 上下两环各 24 点


def test_spiral_no_column_when_radius_zero():
    p = StairParams(stair_type=SPIRAL, center_radius=0.0)
    buf = MeshBuffer()
    stringers.build(solve(p), p, buf)
    assert buf.face_count == 0                         # 中心半径为 0 时没有柱子
