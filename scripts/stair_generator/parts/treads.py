"""台阶面组：踏板 + 平台板"""
from ..layout import Flight, Spiral


def build(elements, p, buf):
    for el in elements:
        if isinstance(el, Spiral):
            _spiral_treads(el, p, buf)
        elif isinstance(el, Flight):
            _flight_treads(el, p, buf)
        else:
            _landing_board(el, p, buf)


def _flight_treads(f, p, buf):
    h, d, t = p.riser_height, p.step_depth, p.tread_thickness
    half = p.stair_width / 2.0
    count = f.step_count - 1 if f.ends_in_landing else f.step_count
    for i in range(1, count + 1):
        buf.append_box(f.frame, (-half, half), (i * h - t, i * h), ((i - 1) * d, i * d))


def _spiral_treads(sp, p, buf):
    """螺旋踏板：每阶一块扇形楔体（内外半径 × 单阶转角）"""
    t = p.tread_thickness
    r0, r1 = sp.inner_radius, sp.outer_radius
    for i in range(1, sp.step_count + 1):
        ta, tb = (i - 1) * sp.theta_step, i * sp.theta_step
        y0, y1 = i * sp.riser_height - t, i * sp.riser_height
        # 径向倒序（先外后内）：极坐标下 径向 × 上 = -角向，与盒体 (x, y, s) 右手系相反，
        # 不反转会导致六个面的法线全部朝内
        ring = ((r1, ta), (r0, ta), (r0, tb), (r1, tb))
        buf.append_hexahedron([sp.point(r, y0, th) for (r, th) in ring]
                              + [sp.point(r, y1, th) for (r, th) in ring])


def _landing_board(l, p, buf):
    t = p.tread_thickness
    buf.append_box(l.frame, (l.x_min, l.x_max),
                   (l.top_height - t, l.top_height), (0.0, l.depth))
