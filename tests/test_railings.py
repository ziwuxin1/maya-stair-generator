from stair_generator.layout import solve
from stair_generator.mesh_buffer import MeshBuffer
from stair_generator.params import StairParams, L_SHAPE, RAIL_NONE, RAIL_LEFT, SPIRAL, clamp_params
from stair_generator.parts import railings


def test_straight_both_sides():
    p = StairParams()
    buf = MeshBuffer()
    railings.build(solve(p), p, buf)
    # 每侧：1 扶手 + (ceil(360/50)+1)=9 立柱 = 10 个六面体
    assert buf.face_count == 10 * 2 * 6
    assert (55.0, 350.0, 360.0) in buf.points          # 左侧扶手后端顶 (xc-r=55, h+rh+L*h/d=350)


def test_rail_none():
    p = StairParams(rail_side=RAIL_NONE)
    buf = MeshBuffer()
    railings.build(solve(p), p, buf)
    assert buf.face_count == 0


def test_rail_left_only():
    p = StairParams(rail_side=RAIL_LEFT)
    buf = MeshBuffer()
    railings.build(solve(p), p, buf)
    assert buf.face_count == 10 * 6


def test_l_has_landing_rails():
    p = clamp_params(StairParams(stair_type=L_SHAPE))
    buf = MeshBuffer()
    railings.build(solve(p), p, buf)
    # f1(n=5,L=150): 每侧 1+4=5；f2(n=6,L=180): 每侧 1+5=6；平台 2 边: 每边 1+(ceil(120/50)+1)=1+4=5
    assert buf.face_count == ((5 + 6) * 2 + 5 * 2) * 6


def test_l_landing_rail_filters_by_side():
    p = clamp_params(StairParams(stair_type=L_SHAPE, rail_side=RAIL_LEFT))
    buf = MeshBuffer()
    railings.build(solve(p), p, buf)
    # 左转 L 的平台侧边在 -x（右侧），选 Left 时被过滤掉，只剩远端边
    # 跑段仅左侧：f1 五个 + f2 六个 = 11；平台远端边 1 扶手 + 4 立柱 = 5
    assert buf.face_count == (11 + 5) * 6


def test_spiral_railings_count():
    p = StairParams(stair_type=SPIRAL)
    buf = MeshBuffer()
    railings.build(solve(p), p, buf)
    # 每侧：n+1=13 立柱 + n=12 扶手段 = 25 个六面体，内外两侧共 50
    assert buf.face_count == ((2 * 12 + 1) * 2) * 6

    none = MeshBuffer()
    q = StairParams(stair_type=SPIRAL, rail_side=RAIL_NONE)
    railings.build(solve(q), q, none)
    assert none.face_count == 0
