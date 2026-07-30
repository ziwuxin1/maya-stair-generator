"""侧梁面组：Closed 封闭侧板 / Sawtooth 锯齿块，平台外沿水平梁（两样式共用）；螺旋梯则是中心柱"""
from ..layout import Flight, Spiral, edge_rect
from ..params import CLOSED

# 中心柱分 24 段 = 每段 15 度，小于默认 30 度软硬边阈值，
# 所以柱子侧面会被自动判为软边，看起来是光滑的圆柱
COLUMN_SEGMENTS = 24


def build(elements, p, buf):
    for el in elements:
        if isinstance(el, Spiral):
            _center_column(el, p, buf)
        elif isinstance(el, Flight):
            if p.stringer_style == CLOSED:
                _closed_plates(el, p, buf)
            else:
                _sawtooth_prisms(el, p, buf)
        else:
            _landing_beams(el, p, buf)


def _tread_run(f, p):
    """跑段上的踏板数与覆盖长度（ends_in_landing 时最后一步归平台）"""
    n = f.step_count - 1 if f.ends_in_landing else f.step_count
    return n, n * p.step_depth


def _side_ranges(p):
    half = p.stair_width / 2.0
    sw = p.stringer_width
    return ((-half, -half + sw), (half - sw, half))


def _closed_plates(f, p, buf):
    h, t = p.riser_height, p.tread_thickness
    n, length = _tread_run(f, p)
    if length <= 0.0:
        return
    top_f, top_b = h, h + n * h          # 顶沿坡线：过各阶前上角
    depth = h + t                        # 板的竖向厚度
    for x0, x1 in _side_ranges(p):
        buf.append_slanted_box(f.frame, (x0, x1), (0.0, length),
                               top_f - depth, top_b - depth, top_f, top_b)


def sawtooth_profile(n, p):
    """锯齿侧梁截面 (s, y)，侧视逆时针：先沿底部直斜面前->后，再沿顶部锯齿后->前。

    底斜线 y = (h/d)·s - t - h 恰穿过原每阶方块的底后角，故棱柱完整包含旧几何，
    外观由"角点相接的散块"变为"连通实体 + 笔直斜底面"。
    """
    h, d, t = p.riser_height, p.step_depth, p.tread_thickness
    prof = [(0.0, -t - h), (n * d, (n - 1) * h - t)]      # 底前 -> 底后
    prof.append((n * d, n * h - t))                       # 顶后
    for i in range(n - 1, 0, -1):                         # 顶部锯齿由后往前
        prof.append((i * d, (i + 1) * h - t))
        prof.append((i * d, i * h - t))
    prof.append((0.0, h - t))                             # 顶前
    return prof


def _sawtooth_prisms(f, p, buf):
    n, _ = _tread_run(f, p)
    if n <= 0:
        return
    profile = sawtooth_profile(n, p)
    for x0, x1 in _side_ranges(p):
        buf.append_prism(f.frame, (x0, x1), profile)


def _center_column(sp, p, buf):
    """螺旋梯用中心柱代替侧梁：从踏板底面之下贯到最高一阶；中心半径为 0 时没有柱子"""
    if sp.inner_radius <= 0.0:
        return
    # append_cylinder 收的是世界坐标，不经过 Spiral.point()，楼层高度得自己叠上去
    buf.append_cylinder((0.0, 0.0), sp.inner_radius,
                        (sp.y_start - p.tread_thickness,
                         sp.y_start + sp.step_count * sp.riser_height),
                        COLUMN_SEGMENTS)


def _landing_beams(l, p, buf):
    h, t, sw = p.riser_height, p.tread_thickness, p.stringer_width
    for e in l.outer_edges:
        x0, x1, s0, s1 = edge_rect(e, sw)
        buf.append_box(l.frame, (x0, x1),
                       (l.top_height - (h + t), l.top_height), (s0, s1))
