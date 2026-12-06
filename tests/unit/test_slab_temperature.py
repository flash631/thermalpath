"""Domains, stopping behavior and limits for the slab temperature inversion."""

import math
from dataclasses import FrozenInstanceError

import numpy as np
import pytest

from thermalpath import (
    SlabTemperatureResult,
    TabulatedConductivity,
    solve_slab_temperature,
)


def solve(**changes):
    """Run a small synthetic default case with explicit overrides."""
    arguments = dict(
        temperature1_k=300,
        temperature2_k=600,
        position_m=0.25,
        thickness_m=1,
        conductivity=TabulatedConductivity((200, 400, 800), (3, 5, 9)),
    )
    arguments.update(changes)
    return solve_slab_temperature(**arguments)


@pytest.mark.parametrize("position", (0, 0.125, 0.5, 0.875, 1))
def test_constant_conductivity(position):
    result = solve(
        position_m=position, conductivity=TabulatedConductivity((200, 800), (5, 5))
    )
    assert result.temperature_k == 300 + 300 * position
    assert result.integral_residual_w_m == 0
    assert result.bracket_k == (result.temperature_k, result.temperature_k)


def test_equal_ends_and_result_immutability():
    result = solve(temperature1_k=350, temperature2_k=350)
    assert result == SlabTemperatureResult(350, 0, (350, 350), 0)
    with pytest.raises(FrozenInstanceError):
        result.temperature_k = 400


def test_reversal_and_geometry_scaling():
    reference = solve()
    reversed_result = solve(temperature1_k=600, temperature2_k=300, position_m=0.75)
    scaled = solve(position_m=0.5, thickness_m=2)
    assert reference == reversed_result == scaled


def test_tolerance_contraction_and_residual():
    coarse = solve(temperature_tolerance_k=1)
    fine = solve(temperature_tolerance_k=1e-10)
    assert coarse.bracket_k[0] <= fine.temperature_k <= coarse.bracket_k[1]
    assert coarse.bracket_k[1] - coarse.bracket_k[0] <= 1
    assert fine.iterations > coarse.iterations
    assert abs(fine.integral_residual_w_m) < abs(coarse.integral_residual_w_m)
    narrow = solve(temperature_tolerance_k=500)
    assert narrow.temperature_k == 450
    assert narrow.iterations == 0
    assert narrow.integral_residual_w_m > 0
    assert (
        solve(
            temperature1_k=600, temperature2_k=300, temperature_tolerance_k=500
        ).integral_residual_w_m
        < 0
    )


@pytest.mark.parametrize(
    "name",
    (
        "temperature1_k",
        "temperature2_k",
        "position_m",
        "thickness_m",
        "temperature_tolerance_k",
    ),
)
@pytest.mark.parametrize("value", (True, None, "300", float("nan"), float("inf"), 1j))
def test_nonreal_and_nonfinite(name, value):
    with pytest.raises(ValueError):
        solve(**{name: value})


@pytest.mark.parametrize(
    "name,value",
    (
        ("temperature1_k", 0),
        ("temperature2_k", -1),
        ("temperature1_k", 199),
        ("temperature2_k", 801),
        ("position_m", -0.1),
        ("position_m", 1.01),
        ("thickness_m", 0),
        ("thickness_m", -1),
        ("temperature_tolerance_k", 0),
        ("temperature_tolerance_k", -1),
        ("conductivity", None),
        ("max_iterations", True),
        ("max_iterations", 1.5),
        ("max_iterations", 0),
        ("max_iterations", -1),
    ),
)
def test_invalid_domains(name, value):
    with pytest.raises(ValueError):
        solve(**{name: value})


@pytest.mark.parametrize("position", (0, 1))
def test_endpoint_calls_still_validate_other_inputs(position):
    for changes in (
        {"temperature1_k": 199},
        {"temperature2_k": 801},
        {"conductivity": None},
        {"temperature_tolerance_k": 0},
        {"max_iterations": 0},
    ):
        with pytest.raises(ValueError):
            solve(position_m=position, **changes)
    with pytest.raises(ValueError):
        solve(temperature1_k=300, temperature2_k=300, position_m=-1)


def test_iteration_limit_and_integer_scalar():
    with pytest.raises(ValueError, match="max_iterations"):
        solve(max_iterations=1)
    assert solve(max_iterations=np.int64(200)) == solve()


def test_stagnation_at_adjacent_temperatures():
    with pytest.raises(ValueError, match="stagnated"):
        solve(
            temperature1_k=300,
            temperature2_k=math.nextafter(300, 400),
            temperature_tolerance_k=1e-20,
        )


def test_arithmetic_range_failures():
    with pytest.raises(ValueError, match="distance fraction"):
        solve(position_m=math.ulp(0.0), thickness_m=1e308)
    with pytest.raises(ValueError, match="target conductivity integral"):
        solve(
            temperature1_k=1,
            temperature2_k=2,
            conductivity=TabulatedConductivity((1, 2), (1e-300, 1e-300)),
            position_m=1e-30,
        )
    with pytest.raises(ValueError, match="integral"):
        solve(conductivity=TabulatedConductivity((200, 800), (1e308, 1e308)))


def test_knot_root_and_table_is_unchanged():
    temperatures, values = [200, 400, 800], [3, 5, 9]
    material = TabulatedConductivity(temperatures, values)
    result = solve(
        temperature1_k=200, temperature2_k=800, position_m=2 / 9, conductivity=material
    )
    assert abs(result.temperature_k - 400) <= 1e-9
    assert material.temperatures_k == tuple(temperatures)
    assert material.conductivities_w_m_k == tuple(values)
