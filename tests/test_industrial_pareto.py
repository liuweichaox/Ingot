import pytest

from ingot_compute.pareto import nondominated
from ingot_core import DatasetRef
from ingot_industrial.constraints import ConstraintSet, Parameter
from ingot_industrial.optimization import Objective, search


def test_pareto_ties_and_dominance():
    assert nondominated(((1., 2.), (2., 1.), (3., 3.), (1., 2.))) == (0, 1, 3)
    assert nondominated(()) == ()
    with pytest.raises(ValueError):
        nondominated(((float("nan"),),))


def test_industrial_tradeoff_and_rejections():
    constraints = ConstraintSet((Parameter("x", "1", 0, 5, 0, 1),), budget=4)
    ref = DatasetRef("a" * 64)
    objectives = (
        Objective("yield", "maximize", 0, (2,), ((0, 3),), ref),
        Objective("waste", "minimize", 0, (1,), ((0, 3),), ref),
    )
    report = search(constraints, objectives, ((0, 1, 2, 3, 4, 5),))
    assert report.evaluated == 6
    assert report.rejected_constraints == 1
    assert report.rejected_extrapolation == 1
    assert report.feasible_count == 4
    assert tuple(c.point for c in report.front) == ((0,), (1,), (2,), (3,))
    assert report.front[-1].predictions == (6, 3)
    assert report.front[-1].cost == 3
    assert not search(constraints, objectives, ((5,),)).front
    with pytest.raises(ValueError):
        search(constraints, objectives, ((0, 0),))
