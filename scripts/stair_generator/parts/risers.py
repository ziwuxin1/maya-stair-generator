"""踢面面组：相邻两阶间的竖直薄板。厚度 = RISER_RATIO × 踏板厚（不单独开参数）。"""
import math

from ..layout import Flight, Spiral

RISER_RATIO = 0.4


def build(elements, p, buf):
    for el in elements:
        if isinstance(el, Spiral):
            _spiral_risers(el, p, buf)
        elif isinstance(el, Flight):
            _flight_risers(el, p, buf)


def _flight_risers(f, p, buf):
    h, d, t = p.riser_height, p.step_depth, p.tread_thickness
    half = p.stair_width / 2.0
    rt = t * RISER_RATIO
    for i in range(1, f.step_count + 1):
        # 第 i 块踢面：从上一阶顶面升到本阶踏板底面（ends_in_landing 时最后一块顶着平台板）
        buf.append_box(f.frame, (-half, half),
                       ((i - 1) * h, i * h - t),
                       ((i - 1) * d, (i - 1) * d + rt))


def _spiral_risers(sp, p, buf):
    """螺旋踢面：立在每阶起始角上的薄楔体，转角按外沿弧长折算，保证外沿厚度 = rt"""
    t = p.tread_thickness
    rt = t * RISER_RATIO
    r0, r1 = sp.inner_radius, sp.outer_radius
    for i in range(1, sp.step_count + 1):
        ta = (i - 1) * sp.theta_step
        tb = ta + math.copysign(rt / r1, sp.theta_step)
        y0, y1 = (i - 1) * sp.riser_height, i * sp.riser_height - t
        # 径向倒序（先外后内）：极坐标下 径向 × 上 = -角向，与盒体 (x, y, s) 右手系相反，
        # 不反转会导致六个面的法线全部朝内
        ring = ((r1, ta), (r0, ta), (r0, tb), (r1, tb))
        buf.append_hexahedron([sp.point(r, y0, th) for (r, th) in ring]
                              + [sp.point(r, y1, th) for (r, th) in ring])
