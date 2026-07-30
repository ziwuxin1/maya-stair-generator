from stair_generator.params import StairParams, clamp_params, clamp_notes, L_SHAPE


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
