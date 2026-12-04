import pytest

from ingot_industrial.constraints import ConstraintSet, LinearLimit, Parameter


def test_joint_constraints_and_cost():
    constraints = ConstraintSet(
        (Parameter("temperature", "degC", 0, 100, 50, 1),
         Parameter("duration", "min", 0, 20, 10, 2)),
        budget=25,
        limits=(LinearLimit("combined_load", (1, 2), 80),),
        fixed_cost=5,
    )
    result = constraints.assess((55, 10))
    assert result.feasible and result.cost == 10
    assert constraints.assess((70, 10)).violations == ("linear:combined_load",)
    assert constraints.assess((110, 20)).violations == (
        "bounds:temperature", "budget", "linear:combined_load"
    )
    assert constraints.assess((50, 0)).cost == 25
    assert constraints.assess((50, 0)).feasible


def test_invalid_constraints():
    p = Parameter("x", "1", 0, 1, 0, 1)
    with pytest.raises(ValueError):
        ConstraintSet((p, p), 1)
    with pytest.raises(ValueError):
        ConstraintSet((p,), 1, (LinearLimit("bad", (1, 2), 3),))
    with pytest.raises(ValueError):
        ConstraintSet((p,), float("nan"))
    with pytest.raises(ValueError):
        ConstraintSet((p,), 1).assess((float("inf"),))
    with pytest.raises(ValueError):
        ConstraintSet((p,), 1).assess(())
    with pytest.raises(ValueError):
        Parameter("x", "1", 0, 1, 2, 1)
