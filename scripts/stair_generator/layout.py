"""布局求解：参数 -> 跑段/平台描述。纯 Python，零 Maya 依赖，可独立单测。"""
import math
from dataclasses import dataclass, field, replace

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
    frame: Frame            # 与第一跑同向；单层时 origin.y=0，多层时由 origin.y 承载楼层高度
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
    theta_start: float = 0.0   # 整段起始转角（多层时接上一层的终点，默认 0 即单层原状）
    y_start: float = 0.0       # 整段起始高度（同上）

    def point(self, r, y, theta):
        """极坐标 -> 世界。theta=0 指向 +Z（与直梯第一跑同向），theta 增大转向 +X"""
        t = theta + self.theta_start
        return (r * math.sin(t), y + self.y_start, r * math.cos(t))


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


def _rot_y(v, a):
    """绕 Y 轴转 a 弧度；a=0 时按原值返回，保证单层结果逐位不变"""
    if a == 0.0:
        return v
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c)


def _vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _solve_floor(p):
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


def _floor_exit(p):
    """一层走完时的位姿 (绕 Y 转角, 平移量)，也就是下一层的起点"""
    H = p.total_height                           # 每层层高
    n = p.step_count                             # 每层台阶数
    d = p.step_depth
    w = p.stair_width
    sgn = 1.0 if p.turn_direction == TURN_LEFT else -1.0
    li = p.landing_index
    steps2 = n - li
    entry_z = (li - 1) * d
    if p.stair_type == STRAIGHT:
        return 0.0, (0.0, H, n * d)
    if p.stair_type == SPIRAL:
        return n * (sgn * math.radians(p.sweep_angle) / n), (0.0, H, 0.0)
    if p.stair_type == L_SHAPE:
        return sgn * math.pi / 2.0, (sgn * (w / 2.0 + steps2 * d), H, entry_z + w / 2.0)
    # U 型：折返 180°
    return math.pi, (sgn * (w + p.flight_gap), H, entry_z - steps2 * d)


def _place(el, ang, off):
    """单层元素先绕 Y 转 ang 再平移 off，返回新对象（原对象不动）"""
    if isinstance(el, Spiral):
        # 螺旋梯以 Y 轴为中心，横向偏移恒为零，只需接续转角与高度
        return replace(el, theta_start=el.theta_start + ang, y_start=el.y_start + off[1])
    origin = _vadd(_rot_y(el.frame.origin, ang), off)
    direction = _rot_y(el.frame.direction, ang)
    if isinstance(el, Flight):
        return Flight(Frame(origin, direction), el.step_count, el.start_step, el.ends_in_landing)
    # top_height 是平台局部高度：各构件都以它作为 to_world 的 y 传入，origin.y 会再加一次。
    # 所以楼层的纵向偏移只能加在 origin 上，这里加就成了双重计数。
    # 平台外沿边用平台局部 (x, s) 坐标，世界变换碰不到它们，原样拷一份即可。
    return Landing(Frame(origin, direction), el.x_min, el.x_max, el.depth,
                   el.top_height, list(el.outer_edges))


def solve(p):
    """StairParams -> 布局元素列表；floor_count > 1 时逐层接续上一层的终点"""
    base = _solve_floor(p)
    if p.floor_count <= 1:
        return base                      # 短路：单层结果与改动前逐位一致
    angle, step = _floor_exit(p)
    out, ang, off = [], 0.0, (0.0, 0.0, 0.0)
    for _ in range(p.floor_count):
        out.extend(_place(el, ang, off) for el in base)
        off = _vadd(off, _rot_y(step, ang))
        ang += angle
    return out
