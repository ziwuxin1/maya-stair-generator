"""栏杆面组：跑段扶手+立柱，平台外沿栏杆"""
import math

from ..layout import Flight, edge_rect
from ..params import RAIL_BOTH, RAIL_LEFT, RAIL_NONE, RAIL_RIGHT

_SIDES = {RAIL_LEFT: (1.0,), RAIL_RIGHT: (-1.0,), RAIL_BOTH: (1.0, -1.0)}


def build(elements, p, buf):
    if p.rail_side == RAIL_NONE:
        return
    sides = _SIDES[p.rail_side]
    for el in elements:
        if isinstance(el, Flight):
            for sgn in sides:
                _flight_rail(el, sgn, p, buf)
        else:
            _landing_rail(el, p, buf)


def _flight_rail(f, sgn, p, buf):
    h, d = p.riser_height, p.step_depth
    r, rh, pw = p.rail_radius, p.rail_height, p.post_width
    xc = sgn * (p.stair_width / 2.0 - pw / 2.0)
    n = f.step_count - 1 if f.ends_in_landing else f.step_count
    length = n * d
    if length <= 0.0:
        return
    slope = h / d
    top0, top1 = h + rh, h + rh + length * slope
    # 扶手：沿坡线的斜盒体
    buf.append_slanted_box(f.frame, (xc - r, xc + r), (0.0, length),
                           top0 - 2 * r, top1 - 2 * r, top0, top1)
    # 立柱：均分（含两端），站在所处踏面，顶到扶手底
    max_step = f.step_count if f.ends_in_landing else n
    k = max(1, int(math.ceil(length / p.post_spacing)))
    for j in range(k + 1):
        s = length * j / k
        step_idx = min(max_step, int(s // d) + 1)
        base = step_idx * h
        rail_bottom = h + rh + s * slope - 2 * r
        buf.append_box(f.frame, (xc - pw / 2.0, xc + pw / 2.0),
                       (base, rail_bottom), (s - pw / 2.0, s + pw / 2.0))


def _landing_rail(l, p, buf):
    r, rh, pw = p.rail_radius, p.rail_height, p.post_width
    top = l.top_height + rh
    sides = _SIDES[p.rail_side]
    for e in l.outer_edges:
        if e.side != 0 and e.side not in sides:    # 远端边是坠落面，不分左右一律保留
            continue
        x0, x1, s0, s1 = edge_rect(e, pw)      # 扶手与立柱共用 pw 宽带；pw 未必等于跑段扶手的 2r（默认 4 < 6，平台扶手略细）
        buf.append_box(l.frame, (x0, x1), (top - 2 * r, top), (s0, s1))
        horiz = (x1 - x0) >= (s1 - s0)         # 边沿走向：沿 x 还是沿 s
        length = (x1 - x0) if horiz else (s1 - s0)
        k = max(1, int(math.ceil(length / p.post_spacing)))
        lo = x0 if horiz else s0
        hi = x1 if horiz else s1
        for j in range(k + 1):
            c = min(max(lo + length * j / k, lo + pw / 2.0), hi - pw / 2.0)
            if horiz:
                buf.append_box(l.frame, (c - pw / 2.0, c + pw / 2.0),
                               (l.top_height, top - 2 * r), (s0, s1))
            else:
                buf.append_box(l.frame, (x0, x1),
                               (l.top_height, top - 2 * r), (c - pw / 2.0, c + pw / 2.0))


