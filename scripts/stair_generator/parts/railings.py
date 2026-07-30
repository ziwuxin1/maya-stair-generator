"""栏杆面组：跑段扶手+立柱，平台外沿栏杆；螺旋梯的扶手随螺旋线爬升"""
import math

from ..layout import Flight, Spiral, edge_rect
from ..params import RAIL_BOTH, RAIL_LEFT, RAIL_NONE, RAIL_RIGHT

_SIDES = {RAIL_LEFT: (1.0,), RAIL_RIGHT: (-1.0,), RAIL_BOTH: (1.0, -1.0)}


def build(elements, p, buf):
    if p.rail_side == RAIL_NONE:
        return
    sides = _SIDES[p.rail_side]
    for el in elements:
        if isinstance(el, Spiral):
            for sgn in sides:
                _spiral_rail(el, sgn, p, buf)
        elif isinstance(el, Flight):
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


def _spiral_rail(sp, sgn, p, buf):
    """螺旋梯栏杆：每阶一根立柱（含首尾共 n+1 根）+ n 段随螺旋线爬升的扶手"""
    r, rh, pw = p.rail_radius, p.rail_height, p.post_width
    h, n = sp.riser_height, sp.step_count
    # 左(+1)贴内圈、右(-1)贴外圈，与直梯 +x 为行进方向左侧的约定一致
    rs = (sp.inner_radius + pw / 2.0) if sgn > 0 else (sp.outer_radius - pw / 2.0)
    dt = (pw / 2.0) / rs                       # 立柱半角：外弧长 pw/2 对应的转角
    for i in range(n + 1):
        theta = i * sp.theta_step
        base, top = i * h, i * h + rh - 2 * r  # 站在第 i 阶踏面，顶到扶手底
        _spiral_wedge(sp, buf, (rs - pw / 2.0, rs + pw / 2.0),
                      (theta - dt, theta + dt), (base, top), (base, top))
    for i in range(1, n + 1):
        ya, yb = (i - 1) * h + rh, i * h + rh   # 两端各自的扶手顶面高度
        _spiral_wedge(sp, buf, (rs - r, rs + r),
                      ((i - 1) * sp.theta_step, i * sp.theta_step),
                      (ya - 2 * r, ya), (yb - 2 * r, yb))


def _spiral_wedge(sp, buf, radii, thetas, y_a, y_b):
    """螺旋楔块：径向按 外->内 给点（径向×上×角向是左手系，倒序才不翻法线）。

    radii=(内, 外)，thetas=(起, 止)，y_a/y_b 为起止两端各自的 (底, 顶) 高度。
    """
    r_in, r_out = radii
    ta, tb = thetas
    (a0, a1), (b0, b1) = y_a, y_b
    buf.append_hexahedron([sp.point(r, y, t) for (r, y, t) in (
        (r_out, a0, ta), (r_in, a0, ta), (r_in, b0, tb), (r_out, b0, tb),
        (r_out, a1, ta), (r_in, a1, ta), (r_in, b1, tb), (r_out, b1, tb))])


