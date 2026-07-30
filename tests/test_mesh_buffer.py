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


def _centroid(pts):
    n = float(len(pts))
    return tuple(sum(p[i] for p in pts) / n for i in range(3))


def _rect_profile():
    return [(0.0, 0.0), (10.0, 0.0), (10.0, 5.0), (0.0, 5.0)]   # (s, y) 侧视逆时针


def test_append_prism_counts():
    b = MeshBuffer()
    b.append_prism(_frame(), (-1.0, 1.0), _rect_profile())
    assert len(b.points) == 8                      # 两端盖各 4 点
    assert b.face_counts == [4, 4, 4, 4, 4, 4]     # 2 端盖 + 4 侧面
    assert len(b.face_connects) == 24
    assert len(b.uv_ids) == 24


def test_append_prism_normals_point_outward():
    from stair_generator.mesh_buffer import _face_normal
    b = MeshBuffer()
    b.append_prism(_frame(), (-1.0, 1.0), _rect_profile())
    center = _centroid(b.points)
    at = 0
    for count in b.face_counts:
        face = [b.points[j] for j in b.face_connects[at:at + count]]
        normal = _face_normal(face)
        fc = _centroid(face)
        # 凸棱柱：每个面的法线必须背离整体质心
        assert sum(normal[k] * (fc[k] - center[k]) for k in range(3)) > 0, face
        at += count
