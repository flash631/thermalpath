"""Radial temperature domains, boundary returns and iteration diagnostics."""

import math
from dataclasses import FrozenInstanceError

import numpy as np
import pytest

from thermalpath import (
    RadialTemperatureResult,
    TabulatedConductivity,
    solve_cylinder_temperature,
    solve_sphere_temperature,
)

SOLVERS = (solve_cylinder_temperature, solve_sphere_temperature)


def solve(solver, **changes):
    arguments = dict(
        inner_temperature_k=300,
        outer_temperature_k=600,
        inner_radius_m=1,
        outer_radius_m=3,
        radius_m=1.25,
        conductivity=TabulatedConductivity((200, 400, 800), (3, 5, 9)),
    )
    arguments.update(changes)
    return solver(**arguments)


@pytest.mark.parametrize("solver", SOLVERS)
def test_equal_ends_and_immutable_result(solver):
    result = solve(solver, inner_temperature_k=350, outer_temperature_k=350)
    assert result == RadialTemperatureResult(350, 0, (350, 350), 0)
    with pytest.raises(FrozenInstanceError):
        result.temperature_k = 400


@pytest.mark.parametrize("solver", SOLVERS)
@pytest.mark.parametrize("radius,expected", ((1, 300), (3, 600)))
def test_exact_boundary_returns(solver, radius, expected):
    result = solve(solver, radius_m=radius)
    assert result == RadialTemperatureResult(expected, 0, (expected, expected), 0)


@pytest.mark.parametrize("solver", SOLVERS)
@pytest.mark.parametrize("radius", (1, 1.25, 2, 2.75, 3))
def test_constant_k_analytical_profile(solver, radius):
    fraction = (
        math.log(radius) / math.log(3)
        if solver is solve_cylinder_temperature
        else (1 - 1 / radius) / (1 - 1 / 3)
    )
    result = solve(
        solver, radius_m=radius, conductivity=TabulatedConductivity((200, 800), (5, 5))
    )
    assert abs(result.temperature_k - (300 + 300 * fraction)) <= 1e-9


@pytest.mark.parametrize("solver", SOLVERS)
def test_tolerance_contraction_and_residual(solver):
    coarse = solve(solver, temperature_tolerance_k=1)
    fine = solve(solver)
    assert coarse.bracket_k[0] <= fine.temperature_k <= coarse.bracket_k[1]
    assert coarse.bracket_k[1] - coarse.bracket_k[0] <= 1
    assert fine.iterations > coarse.iterations
    assert abs(fine.integral_residual_w_m) < abs(coarse.integral_residual_w_m)
    narrow = solve(solver, temperature_tolerance_k=500)
    assert narrow.temperature_k == 450
    assert narrow.iterations == 0
    assert solve(solver, max_iterations=np.int64(200)) == fine


@pytest.mark.parametrize("solver", SOLVERS)
@pytest.mark.parametrize("scale", (1e-200, 1e200))
def test_common_radius_scaling(solver, scale):
    expected = solve(solver)
    scaled = solve(
        solver, inner_radius_m=scale, outer_radius_m=3 * scale, radius_m=1.25 * scale
    )
    assert abs(scaled.temperature_k - expected.temperature_k) <= 1e-9


@pytest.mark.parametrize("solver", SOLVERS)
@pytest.mark.parametrize(
    "name",
    (
        "inner_temperature_k",
        "outer_temperature_k",
        "inner_radius_m",
        "outer_radius_m",
        "radius_m",
        "temperature_tolerance_k",
    ),
)
@pytest.mark.parametrize("value", (True, None, "300", float("nan"), float("inf"), 1j))
def test_nonreal_and_nonfinite(solver, name, value):
    with pytest.raises(ValueError):
        solve(solver, **{name: value})


@pytest.mark.parametrize("solver", SOLVERS)
@pytest.mark.parametrize(
    "name,value",
    (
        ("inner_temperature_k", 0),
        ("outer_temperature_k", -1),
        ("inner_temperature_k", 199),
        ("outer_temperature_k", 801),
        ("inner_radius_m", 0),
        ("inner_radius_m", -1),
        ("outer_radius_m", 1),
        ("outer_radius_m", 0.5),
        ("radius_m", 0),
        ("radius_m", 0.5),
        ("radius_m", 3.1),
        ("temperature_tolerance_k", 0),
        ("temperature_tolerance_k", -1),
        ("conductivity", None),
        ("max_iterations", True),
        ("max_iterations", 1.5),
        ("max_iterations", 0),
        ("max_iterations", -1),
    ),
)
def test_invalid_domains(solver, name, value):
    with pytest.raises(ValueError):
        solve(solver, **{name: value})


@pytest.mark.parametrize("solver", SOLVERS)
@pytest.mark.parametrize("radius", (1, 3))
def test_boundaries_and_equal_ends_still_validate(solver, radius):
    for changes in (
        {"inner_temperature_k": 199},
        {"outer_temperature_k": 801},
        {"conductivity": None},
        {"temperature_tolerance_k": 0},
        {"max_iterations": 0},
    ):
        with pytest.raises(ValueError):
            solve(solver, radius_m=radius, **changes)
    with pytest.raises(ValueError):
        solve(solver, inner_temperature_k=300, outer_temperature_k=300, radius_m=4)


@pytest.mark.parametrize("solver", SOLVERS)
def test_iteration_limit_and_stagnation(solver):
    with pytest.raises(ValueError, match="max_iterations"):
        solve(solver, max_iterations=1)
    with pytest.raises(ValueError, match="stagnated"):
        solve(
            solver,
            outer_temperature_k=math.nextafter(300, 400),
            temperature_tolerance_k=1e-20,
        )


@pytest.mark.parametrize("solver", SOLVERS)
def test_inherited_integral_range(solver):
    with pytest.raises(ValueError, match="integral"):
        solve(solver, conductivity=TabulatedConductivity((200, 800), (1e308, 1e308)))
    with pytest.raises(ValueError, match="target conductivity integral"):
        solve(
            solver,
            inner_temperature_k=1,
            outer_temperature_k=2,
            conductivity=TabulatedConductivity((1, 2), (1e-310, 1e-310)),
            radius_m=math.nextafter(1, 3),
        )


def test_unrepresentable_sphere_fraction_is_rejected():
    with pytest.raises(ValueError, match="radial resistance fraction"):
        solve(
            solve_sphere_temperature,
            inner_radius_m=1e-200,
            outer_radius_m=1e200,
            radius_m=1e150,
        )
