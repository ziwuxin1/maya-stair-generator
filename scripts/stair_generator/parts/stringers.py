"""侧梁面组：Closed 封闭侧板 / Sawtooth 锯齿块，平台外沿水平梁（两样式共用）"""
from ..layout import Flight, edge_rect
from ..params import CLOSED


def build(elements, p, buf):
    for el in elements:
        if isinstance(el, Flight):
            if p.stringer_style == CLOSED:
                _closed_plates(el, p, buf)
            else:
                _sawtooth_blocks(el, p, buf)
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


def _sawtooth_blocks(f, p, buf):
    h, d, t = p.riser_height, p.step_depth, p.tread_thickness
    n, _ = _tread_run(f, p)
    for x0, x1 in _side_ranges(p):
        for i in range(1, n + 1):
            buf.append_box(f.frame, (x0, x1),
                           ((i - 1) * h - t, i * h - t),
                           ((i - 1) * d, i * d))


def _landing_beams(l, p, buf):
    h, t, sw = p.riser_height, p.tread_thickness, p.stringer_width
    for e in l.outer_edges:
        x0, x1, s0, s1 = edge_rect(e, sw)
        buf.append_box(l.frame, (x0, x1),
                       (l.top_height - (h + t), l.top_height), (s0, s1))
