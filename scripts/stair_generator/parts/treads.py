"""台阶面组：踏板 + 平台板"""
from ..layout import Flight


def build(elements, p, buf):
    for el in elements:
        if isinstance(el, Flight):
            _flight_treads(el, p, buf)
        else:
            _landing_board(el, p, buf)


def _flight_treads(f, p, buf):
    h, d, t = p.riser_height, p.step_depth, p.tread_thickness
    half = p.stair_width / 2.0
    count = f.step_count - 1 if f.ends_in_landing else f.step_count
    for i in range(1, count + 1):
        buf.append_box(f.frame, (-half, half), (i * h - t, i * h), ((i - 1) * d, i * d))


def _landing_board(l, p, buf):
    t = p.tread_thickness
    buf.append_box(l.frame, (l.x_min, l.x_max),
                   (l.top_height - t, l.top_height), (0.0, l.depth))
