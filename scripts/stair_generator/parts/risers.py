"""踢面面组：相邻两阶间的竖直薄板。厚度 = RISER_RATIO × 踏板厚（不单独开参数）。"""
from ..layout import Flight

RISER_RATIO = 0.4


def build(elements, p, buf):
    for el in elements:
        if isinstance(el, Flight):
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
