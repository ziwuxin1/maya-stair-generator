from stair_generator.params import StairParams, clamp_params, L_SHAPE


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
