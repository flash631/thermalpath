"""Domain, sign, scaling, insulation and iteration checks."""

import math
from dataclasses import FrozenInstanceError

import pytest

from thermalpath import (
    Convection,
    TabulatedConductivity,
    solve_slab_convection,
    solve_slab_temperature,
)


def solve(**changes):
    options = dict(
        convection1=Convection(10, 450),
        convection2=Convection(30, 250),
        thickness_m=0.1,
        area_m2=0.5,
        conductivity=TabulatedConductivity((200, 300, 600), (2, 4, 3)),
    )
    options.update(changes)
    return solve_slab_convection(**options)


def test_reversal_area_and_interior():
    result = solve()
    reverse = solve(convection1=Convection(30, 250), convection2=Convection(10, 450))
    assert reverse.temperature1_k == result.temperature2_k
    assert reverse.temperature2_k == result.temperature1_k
    assert reverse.heat_flux_w_m2 == -result.heat_flux_w_m2
    assert reverse.conduction_residual_w_m2 == -result.conduction_residual_w_m2
    assert reverse.bracket_w_m2 == tuple(-v for v in reversed(result.bracket_w_m2))
    scaled = solve(area_m2=1.5)
    assert scaled.heat_flux_w_m2 == result.heat_flux_w_m2
    assert scaled.power_w == 3 * result.power_w
    interior = solve_slab_temperature(
        result.temperature1_k,
        result.temperature2_k,
        position_m=0.05,
        thickness_m=0.1,
        conductivity=TabulatedConductivity((200, 300, 600), (2, 4, 3)),
    )
    assert result.temperature2_k < interior.temperature_k < result.temperature1_k
    with pytest.raises(FrozenInstanceError):
        result.power_w = 0


@pytest.mark.parametrize(
    "h1,h2,ta,tb,expected",
    [
        (0, 20, 400, 300, 300),
        (20, 0, 400, 300, 400),
        (20, 30, 350, 350, 350),
        (0, 20, 350, 350, 350),
    ],
)
def test_exact_limits(h1, h2, ta, tb, expected):
    r = solve(convection1=Convection(h1, ta), convection2=Convection(h2, tb))
    assert r.temperature1_k == r.temperature2_k == expected
    assert r.heat_flux_w_m2 == r.power_w == r.conduction_residual_w_m2 == 0
    assert r.bracket_w_m2 == (0, 0) and r.iterations == 0


@pytest.mark.parametrize(
    "key", ["thickness_m", "area_m2", "flux_tolerance_w_m2", "temperature_tolerance_k"]
)
@pytest.mark.parametrize("value", [0, -1, math.nan, math.inf, True, "1", None])
def test_invalid_positive_inputs(key, value):
    with pytest.raises(ValueError):
        solve(**{key: value})


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "2", None])
def test_invalid_iterations(value):
    with pytest.raises(ValueError, match="max_iterations"):
        solve(max_iterations=value)


@pytest.mark.parametrize(
    "change",
    [
        {"conductivity": 2},
        {"convection1": 1},
        {"convection2": None},
        {"convection1": Convection(0, 199)},
        {"convection2": Convection(20, 601)},
        {"convection1": Convection(0, 300), "convection2": Convection(0, 300)},
    ],
)
def test_invalid_boundaries(change):
    with pytest.raises(ValueError):
        solve(**change)


def test_iteration_controls():
    with pytest.raises(ValueError, match="max_iterations"):
        solve(max_iterations=1)
    with pytest.raises(ValueError, match="stagnated"):
        solve(
            thickness_m=0.01, flux_tolerance_w_m2=1e-300, temperature_tolerance_k=1e-300
        )
    result = solve(flux_tolerance_w_m2=1e6, temperature_tolerance_k=1e6)
    assert result.iterations == 0
    exact = solve(
        convection1=Convection(2, 400),
        convection2=Convection(2, 300),
        thickness_m=1,
        conductivity=TabulatedConductivity((200, 600), (1, 1)),
    )
    assert exact.heat_flux_w_m2 == 50 and exact.bracket_w_m2 == (50, 50)


@pytest.mark.parametrize(
    "change",
    [
        {"area_m2": 1e308},
        {"thickness_m": 1e-310},
        {"convection1": Convection(1e-300, 450), "convection2": Convection(1e300, 250)},
        {"convection1": Convection(1e308, 450), "convection2": Convection(1e308, 250)},
        {
            "convection1": Convection(1e-320, 450),
            "convection2": Convection(1e-320, 250),
            "area_m2": 1e-300,
        },
    ],
)
def test_unrepresentable_arithmetic(change):
    with pytest.raises(ValueError):
        solve(**change)
