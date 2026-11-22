"""Radiation domains, root-solver contracts and explicit failure paths."""

import math
from dataclasses import FrozenInstanceError

import pytest

from thermalpath import (
    Convection,
    SurfaceEquilibriumResult,
    radiation_heat_flux,
    solve_surface_equilibrium,
)

INVALID = [True, "300", None, 1j, float("nan"), float("inf"), -float("inf")]


@pytest.mark.parametrize("value", [*INVALID, 0, -1])
@pytest.mark.parametrize("index", [0, 1])
def test_radiation_temperature_domains(value, index):
    args = [300.0, 250.0, 0.8]
    args[index] = value
    with pytest.raises(ValueError):
        radiation_heat_flux(*args)


@pytest.mark.parametrize("value", [*INVALID, -0.01, 1.01, 10**400])
def test_emissivity_domains(value):
    with pytest.raises(ValueError):
        radiation_heat_flux(300, 250, value)
    with pytest.raises(ValueError):
        solve_surface_equilibrium(100, value, 250, (1, 1000))


@pytest.mark.parametrize("emissivity", [0, 0.1, 1])
def test_equal_temperature_limit(emissivity):
    assert radiation_heat_flux(300, 300, emissivity) == 0
    assert radiation_heat_flux(1e200, 1e200, emissivity) == 0


def test_zero_emissivity_and_sign_reversal():
    assert radiation_heat_flux(1e200, 1e100, 0) == 0
    with pytest.raises(ValueError):
        radiation_heat_flux(0, 300, 0)
    outward = radiation_heat_flux(350, 300, 0.8)
    assert outward > 0
    assert radiation_heat_flux(300, 350, 0.8) == -outward
    assert radiation_heat_flux(350, 300, 0.4) == outward / 2


@pytest.mark.parametrize(
    "args",
    [
        (1e200, 300, 1),
        (1e100, 300, 1),
        (1e308, 1e307, 1),
        (300, 250, 1e-320),
        (1e-200, 2e-200, 1),
        (1e-90, 2e-90, 1),
    ],
)
def test_radiation_range_errors(args):
    with pytest.raises(ValueError):
        radiation_heat_flux(*args)


@pytest.mark.parametrize("key", ["heat_flux_w_m2", "surroundings_temperature_k"])
@pytest.mark.parametrize("value", INVALID)
def test_solver_scalar_domains(key, value):
    args = dict(
        heat_flux_w_m2=100,
        emissivity=0.8,
        surroundings_temperature_k=300,
        temperature_bounds_k=(1, 1000),
    )
    args[key] = value
    with pytest.raises(ValueError):
        solve_surface_equilibrium(**args)


@pytest.mark.parametrize("value", [*INVALID, 0, -1])
def test_tolerance_domains(value):
    with pytest.raises(ValueError):
        solve_surface_equilibrium(
            100, 0.8, 300, (1, 1000), temperature_tolerance_k=value
        )


@pytest.mark.parametrize("value", [True, 0, -1, 1.5, "100", None, float("inf")])
def test_iteration_domains(value):
    with pytest.raises(ValueError, match="positive integer"):
        solve_surface_equilibrium(100, 0.8, 300, (1, 1000), max_iterations=value)


@pytest.mark.parametrize(
    "bounds", [None, "1,1000", (), (1,), (1, 2, 3), (300, 300), (400, 300)]
)
def test_bracket_shape_and_order(bounds):
    with pytest.raises(ValueError):
        solve_surface_equilibrium(100, 0.8, 300, bounds)


@pytest.mark.parametrize("value", [*INVALID, 0, -1])
@pytest.mark.parametrize("index", [0, 1])
def test_bracket_temperature_domains(value, index):
    bounds = [1, 1000]
    bounds[index] = value
    with pytest.raises(ValueError):
        solve_surface_equilibrium(100, 0.8, 300, bounds)


@pytest.mark.parametrize("value", [0, {}, (7, 300), "film"])
def test_convection_type(value):
    with pytest.raises(ValueError, match="Convection or None"):
        solve_surface_equilibrium(100, 0.8, 300, (1, 1000), convection=value)


@pytest.mark.parametrize("source", [-100, 0, 100])
@pytest.mark.parametrize("convection", [None, Convection(0, 300)])
def test_no_anchor_is_rejected(source, convection):
    with pytest.raises(ValueError, match="positive emissivity"):
        solve_surface_equilibrium(source, 0, 300, (1, 1000), convection=convection)


@pytest.mark.parametrize("bounds", [(1, 250), (500, 1000)])
def test_nonbracketing_bounds(bounds):
    with pytest.raises(ValueError, match="do not bracket"):
        solve_surface_equilibrium(100, 0.8, 300, bounds)


def test_extraction_without_positive_equilibrium():
    with pytest.raises(ValueError, match="do not bracket"):
        solve_surface_equilibrium(-1000, 1, 300, (1, 1000))


@pytest.mark.parametrize("bounds", [(300, 400), (200, 300), (200, 400)])
def test_endpoint_and_midpoint_roots(bounds):
    result = solve_surface_equilibrium(0, 0.8, 300, bounds)
    assert result.temperature_k == 300
    assert result.bracket_k == (300, 300)
    assert result.balance_residual_w_m2 == 0
    assert result.iterations == (1 if bounds == (200, 400) else 0)


def test_list_bounds_copy_and_result_immutability():
    bounds = [1, 1000]
    result = solve_surface_equilibrium(100, 0.8, 300, bounds)
    assert isinstance(result, SurfaceEquilibriumResult)
    assert bounds == [1, 1000]
    assert isinstance(result.bracket_k, tuple)
    with pytest.raises(FrozenInstanceError):
        result.temperature_k = 400


def test_bracket_contraction_and_flux_ledger():
    result = solve_surface_equilibrium(
        123.4, 0.8, 270, (1, 1000), convection=Convection(7, 300)
    )
    lower, upper = result.bracket_k
    assert lower <= result.temperature_k <= upper
    assert upper - lower <= 1e-10
    assert upper - lower <= 999 / 2**result.iterations
    assert result.balance_residual_w_m2 == math.fsum(
        (result.radiation_heat_flux_w_m2, result.convection_heat_flux_w_m2, -123.4)
    )
    assert result.iterations <= 44


def test_initial_narrow_bracket():
    result = solve_surface_equilibrium(
        0.1,
        0,
        300,
        (300, 301),
        convection=Convection(1, 300),
        temperature_tolerance_k=2,
    )
    assert result.iterations == 0
    assert result.bracket_k == (300, 301)
    assert result.temperature_k == 300.5
    assert result.balance_residual_w_m2 == pytest.approx(0.4)


def test_iteration_limit_is_not_a_success():
    with pytest.raises(ValueError, match="exceeded max_iterations"):
        solve_surface_equilibrium(100, 0.8, 300, (1, 1000), max_iterations=1)


def test_stagnation_is_not_a_success():
    with pytest.raises(ValueError, match="stagnated"):
        solve_surface_equilibrium(
            1e-13,
            1,
            300,
            (300, math.nextafter(300, math.inf)),
            temperature_tolerance_k=1e-30,
        )


@pytest.mark.parametrize(
    "source,film,bounds",
    [
        (0, Convection(1e308, 300), (1, 1000)),
        (-1.7e308, Convection(1e305, 300), (1000, 1001)),
        (0, Convection(5e-324, 300), (300.1, 300.2)),
    ],
)
def test_solver_arithmetic_range(source, film, bounds):
    with pytest.raises(ValueError):
        solve_surface_equilibrium(source, 0, 300, bounds, convection=film)
