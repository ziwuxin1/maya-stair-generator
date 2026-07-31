"""参数定义：StairParams 数据类（唯一默认值来源）+ PARAMS 元数据表（节点属性与 UI 共用）+ 参数钳制"""
from dataclasses import dataclass, replace

STRAIGHT, L_SHAPE, U_SHAPE, SPIRAL = 0, 1, 2, 3
CLOSED, SAWTOOTH = 0, 1
RAIL_NONE, RAIL_LEFT, RAIL_RIGHT, RAIL_BOTH = 0, 1, 2, 3
TURN_LEFT, TURN_RIGHT = 0, 1
BY_COUNT, BY_RISER = 0, 1


@dataclass(frozen=True)
class StairParams:
    stair_type: int = STRAIGHT
    step_count: int = 12
    total_height: float = 240.0
    stair_width: float = 120.0
    step_depth: float = 30.0
    tread_thickness: float = 5.0
    stringer_style: int = CLOSED
    stringer_width: float = 8.0
    rail_side: int = RAIL_BOTH
    rail_height: float = 90.0
    post_spacing: float = 50.0
    post_width: float = 4.0
    rail_radius: float = 3.0
    landing_index: int = 6
    turn_direction: int = TURN_LEFT
    flight_gap: float = 10.0
    smooth_angle: float = 30.0
    step_mode: int = BY_COUNT
    target_riser: float = 17.5
    center_radius: float = 20.0
    sweep_angle: float = 360.0
    # total_height 是“每层”层高，step_count 是“每层”台阶数，建筑总高 = floor_count * total_height
    floor_count: int = 1

    @property
    def riser_height(self):
        return self.total_height / self.step_count


# 节点属性与 UI 控件共用的元数据。attr=Maya 属性名，field=StairParams 字段名。
PARAMS = (
    dict(attr="stairType", field="stair_type", label="梯型", kind="enum", options=("Straight", "L", "U", "Spiral")),
    dict(attr="stepCount", field="step_count", label="台阶数", kind="int", min=2, max=100),
    dict(attr="totalHeight", field="total_height", label="层高", kind="float", min=10.0, max=10000.0),
    dict(attr="stairWidth", field="stair_width", label="梯宽", kind="float", min=10.0, max=2000.0),
    dict(attr="stepDepth", field="step_depth", label="进深", kind="float", min=5.0, max=200.0),
    dict(attr="treadThickness", field="tread_thickness", label="踏板厚", kind="float", min=0.5, max=20.0),
    dict(attr="stringerStyle", field="stringer_style", label="侧梁样式", kind="enum", options=("Closed", "Sawtooth")),
    dict(attr="stringerWidth", field="stringer_width", label="侧梁厚", kind="float", min=1.0, max=50.0),
    dict(attr="railSide", field="rail_side", label="栏杆位置", kind="enum", options=("None", "Left", "Right", "Both")),
    dict(attr="railHeight", field="rail_height", label="扶手高", kind="float", min=20.0, max=200.0),
    dict(attr="postSpacing", field="post_spacing", label="立柱间距", kind="float", min=10.0, max=500.0),
    dict(attr="postWidth", field="post_width", label="立柱宽", kind="float", min=1.0, max=20.0),
    dict(attr="railRadius", field="rail_radius", label="扶手半径", kind="float", min=0.5, max=15.0),
    dict(attr="landingIndex", field="landing_index", label="平台位置", kind="int", min=1, max=99),
    dict(attr="turnDirection", field="turn_direction", label="转折方向", kind="enum", options=("Left", "Right")),
    dict(attr="flightGap", field="flight_gap", label="U型间隙", kind="float", min=0.0, max=200.0),
    dict(attr="smoothAngle", field="smooth_angle", label="软硬边阈值", kind="float", min=0.0, max=180.0),
    dict(attr="stepMode",    field="step_mode",   label="台阶数来源", kind="enum", options=("ByCount", "ByRiser")),
    dict(attr="targetRiser", field="target_riser", label="目标踏步高", kind="float", min=5.0, max=30.0),
    dict(attr="centerRadius", field="center_radius", label="中心半径", kind="float", min=0.0, max=500.0),
    dict(attr="sweepAngle", field="sweep_angle", label="总转角", kind="float", min=15.0, max=1440.0),
    dict(attr="floorCount", field="floor_count", label="层数", kind="int", min=1, max=20),
)

# 面板三个页签：(标题, 主题色, ((分组标题, (属性名, ...)), ...))
# 梯型不在页签里 —— 它由顶部的梯型选择器承担
PANEL_TABS = (
    ("主体", "#4FD3EA", (
        ("尺寸", ("floorCount", "totalHeight", "stairWidth", "stepDepth")),
        ("踏步", ("stepMode", "stepCount", "targetRiser", "treadThickness", "smoothAngle")),
    )),
    ("结构", "#8FC06A", (
        ("侧梁", ("stringerStyle", "stringerWidth")),
        ("栏杆", ("railSide", "railHeight", "railRadius", "postSpacing", "postWidth")),
    )),
    ("形态", "#A48CE0", (
        ("转折", ("landingIndex", "turnDirection", "flightGap")),
        ("螺旋", ("centerRadius", "sweepAngle")),
    )),
)

_FLOAT_MIN = dict(total_height=10.0, stair_width=10.0, step_depth=5.0, tread_thickness=0.5,
                  stringer_width=1.0, rail_height=20.0, post_spacing=10.0, post_width=1.0,
                  rail_radius=0.5, flight_gap=0.0, smooth_angle=0.0, target_riser=5.0,
                  center_radius=0.0, sweep_angle=15.0)


def derived_step_count(p):
    """ByRiser 下由 层高 ÷ 目标踏步高 推出的阶数（尚未受梯型最小值约束）。

    取最接近的整数级，实际踏步高再由 total_height / step_count 反算，
    所以结果通常与目标值略有出入。
    """
    th = max(_FLOAT_MIN["total_height"], p.total_height)
    tr = max(_FLOAT_MIN["target_riser"], p.target_riser)
    return max(2, min(100, int(round(th / tr))))


def clamp_params(p):
    """防线 2：对派生约束做防御性钳制，返回修正副本（合法时原样返回）"""
    kw = {}
    for f, mn in _FLOAT_MIN.items():
        if getattr(p, f) < mn:
            kw[f] = mn
    if p.step_mode == BY_RISER:
        sc = derived_step_count(p)
    else:
        sc = max(2, p.step_count)
    if p.stair_type != STRAIGHT:
        sc = max(3, sc)
    if sc != p.step_count:
        kw["step_count"] = sc
    li = min(max(1, p.landing_index), sc - 1)
    if li != p.landing_index:
        kw["landing_index"] = li
    fc = max(1, min(20, p.floor_count))
    if fc != p.floor_count:
        kw["floor_count"] = fc
    return replace(p, **kw) if kw else p


def clamp_notes(p):
    """返回本次钳制的说明文本（纯 Python，由节点层转成 displayWarning）"""
    c = clamp_params(p)
    notes = []
    if p.step_mode == BY_RISER:
        # ByRiser 下阶数本就由层高推导，不算钳制；只有推导值又被梯型最小值顶上去才提示
        raw = derived_step_count(p)
        if c.step_count != raw:
            notes.append("按目标踏步高推出 %d 级，不满足当前梯型要求，按 %d 计算"
                         % (raw, c.step_count))
    elif c.step_count != p.step_count:
        notes.append("台阶数 %d 不满足当前梯型要求，按 %d 计算" % (p.step_count, c.step_count))
    if c.landing_index != p.landing_index:
        notes.append("平台位置 %d 超出 [1, %d]，按 %d 计算" % (p.landing_index, c.step_count - 1, c.landing_index))
    return notes


SLIDER_SCALE = 10       # QSlider 只吃整数；float 参数按 1 位小数取整，与数值框精度一致


def to_slider(spec, value):
    """参数值 -> 滑杆整数刻度"""
    if spec["kind"] == "float":
        return int(round(value * SLIDER_SCALE))
    return int(value)


def from_slider(spec, tick):
    """滑杆整数刻度 -> 参数值"""
    if spec["kind"] == "float":
        return tick / float(SLIDER_SCALE)
    return int(tick)
