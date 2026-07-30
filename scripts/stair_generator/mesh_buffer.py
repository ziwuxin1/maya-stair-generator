"""MeshBuffer：攒 顶点/面/UV 数据，节点出口一次性交给 MFnMesh.create。零 Maya 依赖。

八角点约定：0-3 = 底环 (y0)，沿 (x0,s0) -> (x1,s0) -> (x1,s1) -> (x0,s1)；
4-7 = 顶环 (y1)，与底环同序一一对应。
"""

import math

UV_SCALE = 0.01        # 盒式投影：1cm = 0.01 UV（1 米一个 0-1 循环）

# 六面体 6 个面（外向法线，Maya 逆时针绕序；索引对应模块头部的八角点约定）
_HEX_FACES = (
    (0, 1, 2, 3),      # 底 (-y)
    (4, 7, 6, 5),      # 顶 (+y)
    (0, 4, 5, 1),      # 前 (-s)
    (3, 2, 6, 7),      # 后 (+s)
    (1, 5, 6, 2),      # +x 侧（跑段左）
    (0, 3, 7, 4),      # -x 侧（跑段右）
)


class MeshBuffer:
    def __init__(self):
        self.points = []          # [(x, y, z), ...] 世界坐标
        self.face_counts = []     # 每面顶点数
        self.face_connects = []   # 顶点索引平铺
        self.us = []
        self.vs = []
        self.uv_ids = []          # 每个面角的 UV 索引（与 face_connects 对齐）

    @property
    def face_count(self):
        return len(self.face_counts)

    def append_hexahedron(self, corners):
        """corners: 8 个世界坐标点，按模块头部约定排列"""
        base = len(self.points)
        self.points.extend(corners)
        for face in _HEX_FACES:
            self.face_counts.append(4)
            self.face_connects.extend(base + i for i in face)
            self._append_face_uvs([corners[i] for i in face])

    def append_box(self, frame, x_range, y_range, s_range):
        """跑段局部坐标轴对齐盒体 -> 世界六面体"""
        x0, x1 = x_range
        y0, y1 = y_range
        s0, s1 = s_range
        self.append_hexahedron([frame.to_world(x, y, s) for (x, y, s) in (
            (x0, y0, s0), (x1, y0, s0), (x1, y0, s1), (x0, y0, s1),
            (x0, y1, s0), (x1, y1, s0), (x1, y1, s1), (x0, y1, s1))])

    def append_slanted_box(self, frame, x_range, s_range,
                           y_bottom_front, y_bottom_back, y_top_front, y_top_back):
        """端头竖直、顶底沿 s 方向倾斜的盒体（封闭侧板 / 扶手用）"""
        x0, x1 = x_range
        s0, s1 = s_range
        self.append_hexahedron([frame.to_world(x, y, s) for (x, y, s) in (
            (x0, y_bottom_front, s0), (x1, y_bottom_front, s0),
            (x1, y_bottom_back, s1), (x0, y_bottom_back, s1),
            (x0, y_top_front, s0), (x1, y_top_front, s0),
            (x1, y_top_back, s1), (x0, y_top_back, s1))])

    def append_prism(self, frame, x_range, profile):
        """沿 x 方向挤出一个 (s, y) 截面多边形（锯齿侧梁用）。

        profile 按侧视图（s 向右、y 向上）逆时针给点。
        产出 2 个端盖 n 边形 + len(profile) 个侧面四边形。
        """
        x0, x1 = x_range
        n = len(profile)
        base = len(self.points)
        lo = [frame.to_world(x0, y, s) for (s, y) in profile]
        hi = [frame.to_world(x1, y, s) for (s, y) in profile]
        self.points.extend(lo)
        self.points.extend(hi)
        # 侧视逆时针对应 -x 法线：x0 端盖用原序，x1 端盖用逆序，两端法线才都朝外
        self._append_polygon([base + i for i in range(n)], lo)
        self._append_polygon([base + n + i for i in reversed(range(n))],
                             list(reversed(hi)))
        for i in range(n):
            j = (i + 1) % n
            self._append_polygon([base + i, base + n + i, base + n + j, base + j],
                                 [lo[i], hi[i], hi[j], lo[j]])

    def append_cylinder(self, center_xz, radius, y_range, segments):
        """竖直圆柱（螺旋梯中心柱）：segments 个侧面四边形 + 上下两个 n 边形端盖"""
        cx, cz = center_xz
        y0, y1 = y_range
        base = len(self.points)
        # 环上第 k 点角度 2*pi*k/segments：k 增大由 +Z 转向 +X，与 Spiral.point 同向
        ring = []
        for k in range(segments):
            angle = 2.0 * math.pi * k / segments
            ring.append((cx + radius * math.sin(angle),
                         cz + radius * math.cos(angle)))
        lo = [(x, y0, z) for (x, z) in ring]
        hi = [(x, y1, z) for (x, z) in ring]
        self.points.extend(lo)
        self.points.extend(hi)
        # 顶盖用原序（法线 +y），底盖用逆序（法线 -y）
        self._append_polygon([base + segments + k for k in range(segments)], hi)
        self._append_polygon([base + k for k in reversed(range(segments))],
                             list(reversed(lo)))
        for k in range(segments):
            j = (k + 1) % segments
            self._append_polygon(
                [base + k, base + j, base + segments + j, base + segments + k],
                [lo[k], lo[j], hi[j], hi[k]])

    def edge_smoothing(self, threshold_deg):
        """返回 {frozenset({vi, vj}): 是否软边}"""
        cos_limit = math.cos(math.radians(threshold_deg))
        shared = {}            # 边 -> 相邻面的单位法线列表（退化面记 None）
        start = 0
        for cnt in self.face_counts:
            loop = self.face_connects[start:start + cnt]
            start += cnt
            n = _unit_normal(_face_normal([self.points[i] for i in loop]))
            for k in range(cnt):
                key = frozenset((loop[k], loop[(k + 1) % cnt]))
                shared.setdefault(key, []).append(n)
        result = {}
        for key, normals in shared.items():
            # 只有恰好 2 个面共享、两端点不重合、且法线夹角严格小于阈值的边才是软边
            ok = len(key) == 2 and len(normals) == 2 and None not in normals
            result[key] = ok and sum(
                a * b for a, b in zip(normals[0], normals[1])) > cos_limit
        return result

    def _append_polygon(self, indices, pts):
        self.face_counts.append(len(indices))
        self.face_connects.extend(indices)
        self._append_face_uvs(pts)

    def _append_face_uvs(self, pts):
        """盒式投影：取面法线主轴，把其余两轴坐标缩放为 UV（每面独立 4 个 UV）"""
        n = _face_normal(pts)
        ax = max(range(3), key=lambda i: abs(n[i]))
        keep = [i for i in range(3) if i != ax]
        base = len(self.us)
        for pt in pts:
            self.us.append(pt[keep[0]] * UV_SCALE)
            self.vs.append(pt[keep[1]] * UV_SCALE)
        self.uv_ids.extend(range(base, base + len(pts)))


def _unit_normal(n):
    """单位化面法线；零长（退化面）返回 None"""
    length = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
    if length < 1e-9:
        return None
    return (n[0] / length, n[1] / length, n[2] / length)


def _face_normal(pts):
    ax = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1], pts[1][2] - pts[0][2])
    bx = (pts[2][0] - pts[0][0], pts[2][1] - pts[0][1], pts[2][2] - pts[0][2])
    return (ax[1] * bx[2] - ax[2] * bx[1],
            ax[2] * bx[0] - ax[0] * bx[2],
            ax[0] * bx[1] - ax[1] * bx[0])
