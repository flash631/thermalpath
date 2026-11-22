"""Independent 80-digit direct-power and Newton references for surface balance."""

import math
from decimal import Decimal, localcontext

import pytest

from thermalpath import Convection, radiation_heat_flux, solve_surface_equilibrium

SIGMA = Decimal("5.670374419e-8")
TEMPERATURES = [50, 150, 280, 300, 350, 600, 1500]


def number(value):
    """Represent the actual binary input exactly in the decimal reference."""
    return Decimal.from_float(float(value))


def flux(temperature, surroundings, emissivity):
    """Compute the unfactored law independently at 80-digit precision."""
    with localcontext() as context:
        context.prec = 80
        return (
            number(emissivity)
            * SIGMA
            * (number(temperature) ** 4 - number(surroundings) ** 4)
        )


@pytest.mark.parametrize("temperature", TEMPERATURES)
@pytest.mark.parametrize("surroundings", TEMPERATURES)
@pytest.mark.parametrize("emissivity", [0, 0.1, 0.8, 1])
def test_direct_power_flux(temperature, surroundings, emissivity):
    expected = float(flux(temperature, surroundings, emissivity))
    actual = radiation_heat_flux(temperature, surroundings, emissivity)
    assert actual == pytest.approx(expected, rel=3e-14, abs=1e-12)


@pytest.mark.parametrize("direction", [-math.inf, math.inf])
@pytest.mark.parametrize("emissivity", [0.1, 0.8, 1])
def test_adjacent_temperature_flux(direction, emissivity):
    temperature = math.nextafter(300.0, direction)
    expected = float(flux(temperature, 300, emissivity))
    actual = radiation_heat_flux(temperature, 300, emissivity)
    assert actual != 0
    assert actual == pytest.approx(expected, rel=3e-14, abs=0)


CASES = [
    (temperature, surroundings, coefficient, emissivity)
    for temperature in (280, 300, 350, 600)
    for surroundings in (250, 330)
    for coefficient in (0, 7, 40)
    for emissivity in (0, 0.1, 0.8, 1)
    if coefficient or emissivity
]


@pytest.mark.parametrize("temperature,surroundings,coefficient,emissivity", CASES)
def test_manufactured_equilibrium(temperature, surroundings, coefficient, emissivity):
    radiation = flux(temperature, surroundings, emissivity)
    convection = Decimal(coefficient) * Decimal(temperature - 290)
    with localcontext() as context:
        context.prec = 80
        source = float(radiation + convection)
    result = solve_surface_equilibrium(
        source,
        emissivity,
        surroundings,
        (1, 1500),
        convection=Convection(coefficient, 290),
    )
    assert result.temperature_k == pytest.approx(temperature, rel=0, abs=2e-9)
    assert result.radiation_heat_flux_w_m2 == pytest.approx(
        float(radiation), rel=0, abs=2e-7
    )
    assert result.convection_heat_flux_w_m2 == pytest.approx(
        float(convection), rel=0, abs=2e-7
    )
    assert abs(result.balance_residual_w_m2) <= 2e-7


def newton_reference(source):
    """Solve the independent convex quartic from above, without production calls."""
    with localcontext() as context:
        context.prec = 80
        temperature = Decimal(1500)
        emissivity = number(0.8)
        for _ in range(100):
            residual = (
                emissivity * SIGMA * (temperature**4 - Decimal(270) ** 4)
                + 7 * (temperature - 300)
                - number(source)
            )
            if abs(residual) < Decimal("1e-60"):
                return +temperature
            temperature -= residual / (4 * emissivity * SIGMA * temperature**3 + 7)
        raise AssertionError("Independent Newton reference did not converge")


@pytest.mark.parametrize("source", [-100, 0, 100, 1000, 10000])
def test_independent_newton_equilibrium(source):
    reference = newton_reference(source)
    result = solve_surface_equilibrium(
        source, 0.8, 270, (1, 1500), convection=Convection(7, 300)
    )
    assert result.temperature_k == pytest.approx(float(reference), rel=0, abs=2e-9)
    with localcontext() as context:
        context.prec = 80
        radiation = number(0.8) * SIGMA * (reference**4 - Decimal(270) ** 4)
        convection = 7 * (reference - 300)
        assert abs(radiation + convection - number(source)) < Decimal("1e-60")
    assert result.radiation_heat_flux_w_m2 == pytest.approx(
        float(radiation), rel=0, abs=2e-7
    )
    assert result.convection_heat_flux_w_m2 == pytest.approx(
        float(convection), rel=0, abs=2e-7
    )
    assert abs(result.balance_residual_w_m2) <= 2e-7


@pytest.mark.parametrize("source", [-100, 100, 1000])
def test_radiation_only_fourth_root(source):
    with localcontext() as context:
        context.prec = 80
        expected = (Decimal(300) ** 4 + number(source) / SIGMA).sqrt().sqrt()
    result = solve_surface_equilibrium(source, 1, 300, (1, 1500))
    assert result.temperature_k == pytest.approx(float(expected), rel=0, abs=2e-9)
    assert result.convection_heat_flux_w_m2 == 0
    assert result.radiation_heat_flux_w_m2 == pytest.approx(source, rel=0, abs=2e-7)


@pytest.mark.parametrize("source", [-100, 100, 1000])
def test_convection_only_linear_limit(source):
    expected = float(Decimal(300) + Decimal(source) / Decimal(7))
    result = solve_surface_equilibrium(
        source, 0, 270, (1, 1500), convection=Convection(7, 300)
    )
    assert result.temperature_k == pytest.approx(expected, rel=0, abs=2e-9)
    assert result.radiation_heat_flux_w_m2 == 0
    assert result.convection_heat_flux_w_m2 == pytest.approx(source, rel=0, abs=2e-7)
