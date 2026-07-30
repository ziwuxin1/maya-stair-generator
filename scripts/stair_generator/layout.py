"""布局求解：参数 -> 跑段/平台描述。纯 Python，零 Maya 依赖，可独立单测。"""
import math
from dataclasses import dataclass, field

from .params import STRAIGHT, L_SHAPE, SPIRAL, TURN_LEFT


@dataclass(frozen=True)
class Frame:
    """跑段局部坐标系：s=前进距离, x=横向(+x 为行进方向左侧), y=高度"""
    origin: tuple
    direction: tuple

    @property
    def side(self):
        d = self.direction
        return (d[2], 0.0, -d[0])

    def to_world(self, x, y, s):
        o, d, sd = self.origin, self.direction, self.side
        return (o[0] + d[0] * s + sd[0] * x,
                o[1] + y,
                o[2] + d[2] * s + sd[2] * x)


@dataclass
class Flight:
    frame: Frame            # origin.y = 本跑段起始高度
    step_count: int         # 本跑段踏步数（ends_in_landing 时最后一步的踏板由平台板代替）
    start_step: int         # 全局起始阶序号
    ends_in_landing: bool = False


@dataclass(frozen=True)
class Edge:
    """平台外沿边（平台局部 (x, s) 坐标），inward 指向平台内部

    side: +1 = 左(+x)侧边，-1 = 右(-x)侧边，0 = 远端边（坠落面，不按 railSide 过滤）
    """
    a: tuple
    b: tuple
    inward: tuple
    side: int = 0


@dataclass
class Landing:
    frame: Frame            # 与第一跑同向，origin.y = 0（高度用 top_height 绝对值）
    x_min: float
    x_max: float
    depth: float
    top_height: float
    outer_edges: list = field(default_factory=list)


@dataclass(frozen=True)
class Spiral:
    """螺旋梯：极坐标描述。theta_step 已含旋向符号（左转为正）"""
    step_count: int
    inner_radius: float
    outer_radius: float
    theta_step: float          # 每阶转角（弧度）
    riser_height: float

    def point(self, r, y, theta):
        """极坐标 -> 世界。theta=0 指向 +Z（与直梯第一跑同向），theta 增大转向 +X"""
        return (r * math.sin(theta), y, r * math.cos(theta))


def edge_rect(edge, thickness):
    """外沿边 -> 平台局部矩形 (x0, x1, s0, s1)，沿 inward 方向收 thickness"""
    (ax, as0), (bx, bs0) = edge.a, edge.b
    ix, is0 = edge.inward
    x_lo, x_hi = min(ax, bx), max(ax, bx)
    s_lo, s_hi = min(as0, bs0), max(as0, bs0)
    if ix > 0:
        x_hi = x_lo + thickness
    elif ix < 0:
        x_lo = x_hi - thickness
    if is0 > 0:
        s_hi = s_lo + thickness
    elif is0 < 0:
        s_lo = s_hi - thickness
    return (x_lo, x_hi, s_lo, s_hi)


def solve(p):
    """StairParams -> [Flight]、[Spiral] 或 [Flight, Landing, Flight]"""
    h, w, d = p.riser_height, p.stair_width, p.step_depth
    if p.stair_type == STRAIGHT:
        return [Flight(Frame((0.0, 0.0, 0.0), (0.0, 0.0, 1.0)), p.step_count, 0)]

    if p.stair_type == SPIRAL:
        # 总转角均分到每一阶；左转为 +，右转为 -
        sgn = 1.0 if p.turn_direction == TURN_LEFT else -1.0
        return [Spiral(p.step_count, p.center_radius, p.center_radius + w,
                       sgn * math.radians(p.sweep_angle) / p.step_count, h)]

    li = p.landing_index
    sgn = 1.0 if p.turn_direction == TURN_LEFT else -1.0
    entry_z = (li - 1) * d                       # 平台入口边 z
    top = li * h                                 # 平台面高
    f1 = Flight(Frame((0.0, 0.0, 0.0), (0.0, 0.0, 1.0)), li, 0, ends_in_landing=True)
    steps2 = p.step_count - li
    lf = Frame((0.0, 0.0, entry_z), (0.0, 0.0, 1.0))

    if p.stair_type == L_SHAPE:
        landing = Landing(lf, -w / 2.0, w / 2.0, w, top)
        outer_x = -sgn * (w / 2.0)               # 出口对侧边
        landing.outer_edges = [
            Edge((-w / 2.0, w), (w / 2.0, w), (0.0, -1.0)),        # 远端边
            Edge((outer_x, 0.0), (outer_x, w), (sgn, 0.0), int(-sgn)),
        ]
        f2 = Flight(Frame(lf.to_world(sgn * w / 2.0, top, w / 2.0), (sgn, 0.0, 0.0)), steps2, li)
        return [f1, landing, f2]

    # U 型
    x2 = sgn * (w + p.flight_gap)                # 第二跑中线（局部 x）
    x_min = min(-w / 2.0, x2 - w / 2.0)
    x_max = max(w / 2.0, x2 + w / 2.0)
    landing = Landing(lf, x_min, x_max, w, top)
    landing.outer_edges = [
        Edge((x_min, w), (x_max, w), (0.0, -1.0)),                 # 远端边
        Edge((x_min, 0.0), (x_min, w), (1.0, 0.0), -1),
        Edge((x_max, 0.0), (x_max, w), (-1.0, 0.0), 1),
    ]
    f2 = Flight(Frame(lf.to_world(x2, top, 0.0), (0.0, 0.0, -1.0)), steps2, li)
    return [f1, landing, f2]
