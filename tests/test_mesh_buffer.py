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


def test_edge_smoothing_box_is_all_hard():
    b = MeshBuffer()
    b.append_box(_frame(), (-1.0, 1.0), (0.0, 2.0), (0.0, 3.0))
    soft = b.edge_smoothing(30.0)
    assert soft                                        # 盒体每条棱都是 90 度折角
    assert all(v is False for v in soft.values())


# 这里故意直接调用私有的 _append_polygon：MeshBuffer 的公开图元
# 从不产出「共享顶点且共面」的两个面，只能手工拼出这种拓扑
def test_edge_smoothing_coplanar_pair_is_soft():
    b = MeshBuffer()
    pts = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 1.0),
           (0.0, 0.0, 1.0), (2.0, 0.0, 0.0), (2.0, 0.0, 1.0)]
    b.points.extend(pts)
    b._append_polygon([0, 1, 2, 3], [pts[i] for i in (0, 1, 2, 3)])
    b._append_polygon([1, 4, 5, 2], [pts[i] for i in (1, 4, 5, 2)])
    soft = b.edge_smoothing(30.0)
    assert soft[frozenset((1, 2))] is True             # 共享棱：两面夹角 0 度
    assert soft[frozenset((0, 1))] is False            # 边界棱只有 1 个面


def test_append_cylinder_counts():
    b = MeshBuffer()
    b.append_cylinder((0.0, 0.0), 5.0, (0.0, 10.0), 8)
    assert len(b.points) == 16                         # 上下两环各 8 点
    assert b.face_count == 10                          # 8 侧面 + 2 端盖
    assert sorted(b.face_counts) == [4] * 8 + [8, 8]
    assert len(b.face_connects) == 8 * 4 + 2 * 8
    assert len(b.uv_ids) == len(b.face_connects)


def test_append_cylinder_normals_point_outward():
    from stair_generator.mesh_buffer import _face_normal
    b = MeshBuffer()
    b.append_cylinder((0.0, 0.0), 5.0, (0.0, 10.0), 8)
    center = _centroid(b.points)
    at = 0
    for count in b.face_counts:
        face = [b.points[j] for j in b.face_connects[at:at + count]]
        normal = _face_normal(face)
        fc = _centroid(face)
        # 圆柱是凸体：端盖和侧面的法线都必须背离整体质心
        assert sum(normal[k] * (fc[k] - center[k]) for k in range(3)) > 0, face
        at += count


def _vertical_edges(buf, smoothing):
    """筛出竖直棱（两端点 xz 相同、y 不同），即圆柱相邻侧面的接缝"""
    keys = []
    for key in smoothing:
        if len(key) != 2:
            continue
        p, q = (buf.points[i] for i in key)
        if abs(p[0] - q[0]) < 1e-9 and abs(p[2] - q[2]) < 1e-9 and abs(p[1] - q[1]) > 1e-9:
            keys.append(key)
    return keys


def test_cylinder_side_edges_are_soft_at_default_threshold():
    b = MeshBuffer()
    b.append_cylinder((0.0, 0.0), 5.0, (0.0, 10.0), 24)
    soft = b.edge_smoothing(30.0)
    verticals = _vertical_edges(b, soft)
    assert verticals
    assert any(v is True for v in soft.values())       # 24 段 -> 折角 15 度 < 30 度，柱面自动软边
    assert any(soft[key] is True for key in verticals)
    hard = b.edge_smoothing(10.0)
    assert all(hard[key] is False for key in verticals)  # 阈值降到 10 度，15 度折角不再合格


def test_edge_smoothing_threshold_zero_hardens_everything():
    b = MeshBuffer()
    pts = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 1.0),
           (0.0, 0.0, 1.0), (2.0, 0.0, 0.0), (2.0, 0.0, 1.0)]
    b.points.extend(pts)
    b._append_polygon([0, 1, 2, 3], [pts[i] for i in (0, 1, 2, 3)])
    b._append_polygon([1, 4, 5, 2], [pts[i] for i in (1, 4, 5, 2)])
    assert b.edge_smoothing(0.0)[frozenset((1, 2))] is False   # 判据是严格小于阈值
