import math

import pytest

from ingot_compute.uncertainty import assess


def test_analytic_standard_errors():
    report = assess([(-1, 1), (0, 0), (1, 3)], [(0,), (2,)])
    assert report.residual_df == 1
    assert report.residual_variance == pytest.approx(8/3)
    center, far = report.predictions
    assert center.mean == pytest.approx(4/3)
    assert center.leverage == pytest.approx(1/3)
    assert center.mean_se == pytest.approx(math.sqrt(8/9))
    assert center.observation_se == pytest.approx(math.sqrt(32/9))
    assert far.above_training_leverage and far.outside_marginal_range


def test_joint_leverage_inside_marginal_ranges():
    rows = [(-2, -2, 0), (-1, -0.9, 1), (0, -0.1, 0),
            (1, 1.1, 2), (2, 2, 3)]
    report = assess(rows, [(0, 0), (-2, 2)])
    assert not report.predictions[0].above_training_leverage
    assert report.predictions[1].above_training_leverage
    assert not report.predictions[1].outside_marginal_range
    with pytest.raises(ValueError):
        assess(rows, [(float("nan"), 0)])
    with pytest.raises(ValueError):
        assess([(i, 2*i, i) for i in range(5)], [(0, 0)])
