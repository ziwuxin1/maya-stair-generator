from stair_generator.layout import Frame
from stair_generator.mesh_buffer import MeshBuffer


def _frame():
    return Frame((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))


def test_append_box_counts_and_corners():
    b = MeshBuffer()
    b.append_box(_frame(), (-1.0, 1.0), (0.0, 2.0), (0.0, 3.0))
    assert len(b.points) == 8
    assert b.face_counts == [4] * 6
    assert len(b.face_connects) == 24
    assert len(b.us) == 24 and len(b.vs) == 24 and len(b.uv_ids) == 24
    assert (1.0, 0.0, 0.0) in b.points
    assert (-1.0, 2.0, 3.0) in b.points


def test_append_box_rotated_frame():
    b = MeshBuffer()
    fr = Frame((10.0, 0.0, 0.0), (1.0, 0.0, 0.0))     # 前进 +X，side=(0,0,-1)
    b.append_box(fr, (0.0, 1.0), (0.0, 1.0), (0.0, 2.0))
    assert (12.0, 0.0, -1.0) in b.points


def test_two_hexahedra_indexing():
    b = MeshBuffer()
    b.append_box(_frame(), (0.0, 1.0), (0.0, 1.0), (0.0, 1.0))
    b.append_box(_frame(), (2.0, 3.0), (0.0, 1.0), (0.0, 1.0))
    assert b.face_count == 12
    assert max(b.face_connects) == 15                  # 第二个盒体顶点索引从 8 起


def test_slanted_box():
    b = MeshBuffer()
    b.append_slanted_box(_frame(), (0.0, 1.0), (0.0, 10.0), -1.0, 4.0, 0.0, 5.0)
    assert (0.0, 5.0, 10.0) in b.points                # 后端顶
    assert (1.0, -1.0, 0.0) in b.points                # 前端底
