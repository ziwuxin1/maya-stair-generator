from stair_generator.params import StairParams, L_SHAPE, U_SHAPE, TURN_RIGHT
from stair_generator.layout import Frame, solve, edge_rect


def test_frame_side_and_to_world():
    fr = Frame((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    assert fr.side == (1.0, 0.0, 0.0)          # 面朝 +Z 时左侧是 +X
    assert fr.to_world(2.0, 3.0, 4.0) == (2.0, 3.0, 4.0)
    fr2 = Frame((10.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    assert fr2.side == (0.0, 0.0, -1.0)
    assert fr2.to_world(1.0, 0.0, 2.0) == (12.0, 0.0, -1.0)


def test_straight():
    els = solve(StairParams())
    assert len(els) == 1
    f = els[0]
    assert (f.step_count, f.start_step, f.ends_in_landing) == (12, 0, False)
    assert f.frame.direction == (0.0, 0.0, 1.0)


def test_l_left():
    f1, landing, f2 = solve(StairParams(stair_type=L_SHAPE))
    assert f1.step_count == 6 and f1.ends_in_landing
    assert landing.frame.origin == (0.0, 0.0, 150.0)
    assert (landing.x_min, landing.x_max, landing.depth, landing.top_height) == (-60.0, 60.0, 120.0, 120.0)
    assert len(landing.outer_edges) == 2
    assert f2.frame.origin == (60.0, 120.0, 210.0)
    assert f2.frame.direction == (1.0, 0.0, 0.0)
    assert (f2.step_count, f2.start_step) == (6, 6)


def test_l_right():
    f2 = solve(StairParams(stair_type=L_SHAPE, turn_direction=TURN_RIGHT))[2]
    assert f2.frame.origin == (-60.0, 120.0, 210.0)
    assert f2.frame.direction == (-1.0, 0.0, 0.0)


def test_u_left():
    f1, landing, f2 = solve(StairParams(stair_type=U_SHAPE))
    assert (landing.x_min, landing.x_max) == (-60.0, 190.0)
    assert len(landing.outer_edges) == 3
    assert f2.frame.origin == (130.0, 120.0, 150.0)
    assert f2.frame.direction == (0.0, 0.0, -1.0)


def test_edge_rect():
    from stair_generator.layout import Edge
    far = Edge((-60.0, 120.0), (60.0, 120.0), (0.0, -1.0))   # 远端边，向内收
    assert edge_rect(far, 8.0) == (-60.0, 60.0, 112.0, 120.0)
    side = Edge((-60.0, 0.0), (-60.0, 120.0), (1.0, 0.0))
    assert edge_rect(side, 8.0) == (-60.0, -52.0, 0.0, 120.0)


def test_l_landing_edges_carry_side():
    landing = solve(StairParams(stair_type=L_SHAPE))[1]
    # 远端边中性(0)；左转时出口对侧边在 -x，即右侧(-1)
    assert [e.side for e in landing.outer_edges] == [0, -1]


def test_u_landing_edges_carry_side():
    landing = solve(StairParams(stair_type=U_SHAPE))[1]
    assert [e.side for e in landing.outer_edges] == [0, -1, 1]
