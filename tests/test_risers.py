from stair_generator.layout import solve
from stair_generator.mesh_buffer import MeshBuffer
from stair_generator.params import StairParams, L_SHAPE, SPIRAL, clamp_params
from stair_generator.parts import risers


def test_straight_risers():
    p = StairParams()
    buf = MeshBuffer()
    risers.build(solve(p), p, buf)
    assert buf.face_count == 12 * 6
    assert (60.0, 15.0, 2.0) in buf.points             # 首块踢面顶后角（h-t=15, rt=0.4*5=2）


def test_l_risers():
    p = clamp_params(StairParams(stair_type=L_SHAPE))
    buf = MeshBuffer()
    risers.build(solve(p), p, buf)
    assert buf.face_count == 12 * 6                    # 两跑各 6 块（平台无踢面，但平台步有）


def test_spiral_risers_count():
    p = StairParams(stair_type=SPIRAL)
    buf = MeshBuffer()
    risers.build(solve(p), p, buf)
    assert buf.face_count == 12 * 6                    # 每阶一块薄扇形踢面
