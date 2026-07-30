from stair_generator.params import (
    PARAMS,
    StairParams,
    clamp_notes,
    clamp_params,
    derived_step_count,
    from_slider,
    to_slider,
    L_SHAPE,
    BY_COUNT,
    BY_RISER,
)


def test_defaults():
    p = StairParams()
    assert p.step_count == 12
    assert p.total_height == 240.0
    assert abs(p.riser_height - 20.0) < 1e-9


def test_clamp_landing_index():
    p = StairParams(stair_type=L_SHAPE, step_count=5, landing_index=99)
    assert clamp_params(p).landing_index == 4


def test_clamp_lu_min_steps():
    p = StairParams(stair_type=L_SHAPE, step_count=2)
    assert clamp_params(p).step_count == 3


def test_clamp_returns_same_when_valid():
    p = StairParams()
    assert clamp_params(p) is p


def test_clamp_notes_reports_lu_min_steps():
    # landing_index 显式给 1，隔离出"仅台阶数被钳制"这一种情形
    p = StairParams(stair_type=L_SHAPE, step_count=2, landing_index=1)
    notes = clamp_notes(p)
    assert len(notes) == 1 and "3" in notes[0]


def test_clamp_notes_reports_both_clamps():
    # 台阶数 2->3 会把默认的 landing_index=6 连带夹到 2，两条说明都应报出
    notes = clamp_notes(StairParams(stair_type=L_SHAPE, step_count=2))
    assert len(notes) == 2


def test_clamp_notes_empty_when_valid():
    assert clamp_notes(StairParams()) == []


def test_slider_float_scales_by_ten():
    spec = dict(kind="float")
    assert to_slider(spec, 240.0) == 2400
    assert from_slider(spec, 2400) == 240.0
    assert to_slider(spec, 4.5) == 45          # 数值框是 1 位小数，刻度一一对应
    assert from_slider(spec, 45) == 4.5


def test_slider_int_maps_directly():
    spec = dict(kind="int")
    assert to_slider(spec, 12) == 12
    assert from_slider(spec, 12) == 12
    assert isinstance(from_slider(spec, 12), int)


def test_slider_covers_every_numeric_param_bound():
    # 量程直接取 PARAMS 的 min/max，每个数值参数的两端都要能整数化且往返一致
    for spec in PARAMS:
        if spec["kind"] == "enum":
            continue
        for bound in (spec["min"], spec["max"]):
            tick = to_slider(spec, bound)
            assert isinstance(tick, int)
            assert abs(from_slider(spec, tick) - bound) < 1e-9


def test_by_riser_derives_step_count():
    # 240/17.5 = 13.71，四舍五入取 14 级，实际踏步高随之落到 240/14
    c = clamp_params(StairParams(step_mode=BY_RISER, total_height=240.0, target_riser=17.5))
    assert c.step_count == 14
    assert abs(c.riser_height - 240.0 / 14) < 1e-9


def test_by_riser_respects_lu_minimum():
    # round(20/30) 只推出 1 级，L 型最小 3 级仍要生效；landing_index 给 1 以隔离出仅台阶数被钳制
    p = StairParams(stair_type=L_SHAPE, step_mode=BY_RISER, total_height=20.0,
                    target_riser=30.0, landing_index=1)
    assert clamp_params(p).step_count == 3
    assert len(clamp_notes(p)) == 1


def test_by_count_ignores_target_riser():
    # BY_COUNT 下目标踏步高只是待用值，不参与台阶数推导
    assert StairParams().step_mode == BY_COUNT
    assert clamp_params(StairParams(target_riser=5.0)).step_count == 12


def test_by_riser_normal_derivation_is_not_a_warning():
    # 240/17.5 -> 14 级，属正常推导而非钳制，不该刷警告
    p = StairParams(stair_type=L_SHAPE, step_mode=BY_RISER,
                    total_height=240.0, target_riser=17.5, landing_index=6)
    assert clamp_params(p).step_count == 14
    assert clamp_notes(p) == []


def test_derived_step_count_is_independent_of_stair_type():
    # 推导只看层高与目标踏步高；梯型最小值是之后才叠加的另一道约束
    for st in (0, 1, 2, 3):
        p = StairParams(stair_type=st, step_mode=BY_RISER,
                        total_height=240.0, target_riser=18.2)
        assert derived_step_count(p) == 13
        assert clamp_params(p).step_count == 13


def test_smooth_angle_default():
    assert StairParams().smooth_angle == 30.0


def test_params_table_has_new_entries():
    attrs = [spec["attr"] for spec in PARAMS]
    for attr in ("smoothAngle", "stepMode", "targetRiser"):
        assert attr in attrs
    assert next(s for s in PARAMS if s["attr"] == "totalHeight")["label"] == "层高"


def test_floor_count_default_is_one():
    # 默认单层，改动前后的结果必须逐位一致
    assert StairParams().floor_count == 1


def test_floor_count_is_clamped():
    # 层数量程 [1, 20]，两端越界都要被拉回
    assert clamp_params(StairParams(floor_count=0)).floor_count == 1
    assert clamp_params(StairParams(floor_count=99)).floor_count == 20


def test_params_table_has_floor_count():
    attrs = [spec["attr"] for spec in PARAMS]
    assert "floorCount" in attrs
    assert next(s for s in PARAMS if s["attr"] == "floorCount")["label"] == "层数"
