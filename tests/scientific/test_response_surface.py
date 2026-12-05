from itertools import product

import pytest

from ingot_compute.response_surface import evaluate_surface, fit_surface, predict


def response(x, z):
    return 1 + 2*x - 3*z + 4*x*z + 5*x*x - 2*z*z


def test_quadratic_prediction():
    train = [(x, z, response(x, z)) for x, z in product((-1, 0, 1), repeat=2)]
    surface = fit_surface(train)
    points = [(0.5, -0.5), (-0.25, 0.75)]
    assert predict(surface, points) == pytest.approx([response(*p) for p in points])
    metrics = evaluate_surface(surface, [(*p, response(*p)) for p in points])
    assert metrics["rmse"] == pytest.approx(0, abs=1e-12)
    assert metrics["outside_training_range"] == 0
    assert evaluate_surface(surface, [(2, 0, response(2, 0)), (*points[0], response(*points[0]))])["outside_training_range"] == 1


def test_design_rejection():
    with pytest.raises(ValueError, match="degrees"):
        fit_surface([(x, z, response(x, z)) for x, z in product((-1, 1), repeat=2)])
    with pytest.raises(ValueError):
        fit_surface([(x, x, response(x, x)) for x in range(10)])
