from stair_generator.layout import solve
from stair_generator.mesh_buffer import MeshBuffer, _face_normal
from stair_generator.params import StairParams, L_SHAPE, SPIRAL, clamp_params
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


def test_spiral_treads_count_and_winding():
    p = StairParams(stair_type=SPIRAL)
    buf = MeshBuffer()
    treads.build(solve(p), p, buf)
    assert buf.face_count == 12 * 6                    # 12 块扇形踏板

    # 单块扇形是凸体：6 个面法线必须全部背离自身重心，否则极坐标喂点的手性反了
    q = StairParams(stair_type=SPIRAL, step_count=3)
    one = MeshBuffer()
    treads.build(solve(q), q, one)
    corners = one.points[:8]                           # 只取第一块扇形
    ctr = [sum(c[k] for c in corners) / 8.0 for k in range(3)]
    start = 0
    for cnt in one.face_counts[:6]:
        pts = [one.points[i] for i in one.face_connects[start:start + cnt]]
        start += cnt
        n = _face_normal(pts)
        mid = [sum(pt[k] for pt in pts) / len(pts) for k in range(3)]
        assert sum(n[k] * (mid[k] - ctr[k]) for k in range(3)) > 0.0


def test_multi_floor_scales_tread_count():
    # 多层是单层结果的整份复制，踏板面数应严格成倍
    def face_count(**kw):
        p = StairParams(**kw)
        buf = MeshBuffer()                             # 每次都用干净的缓冲
        treads.build(solve(p), p, buf)
        return buf.face_count

    assert face_count(floor_count=3) == 3 * face_count(floor_count=1)
    assert (face_count(stair_type=SPIRAL, floor_count=2)
            == 2 * face_count(stair_type=SPIRAL, floor_count=1))
