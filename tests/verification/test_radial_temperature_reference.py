"""Independent integral primitives and quadratic radial-profile references."""

import itertools
import math
from decimal import Decimal, localcontext
from fractions import Fraction

import pytest

from thermalpath import (
    TabulatedConductivity,
    solve_cylinder_temperature,
    solve_sphere_temperature,
)

KNOTS = (250.0, 300.0, 450.0, 700.0, 1000.0)
FAMILIES = (
    (10.0, 10.0, 10.0, 10.0, 10.0),
    (2.0, 4.0, 10.0, 30.0, 50.0),
    (50.0, 30.0, 10.0, 4.0, 2.0),
    (2.0, 40.0, 3.0, 25.0, 10.0),
)
POINTS = (250.0, 275.0, 300.0, 375.0, 450.0, 575.0, 700.0, 850.0, 1000.0)
FRACTIONS = (0.0, 0.125, 0.5, 0.875, 1.0)
GEOMETRIES = ((1.0, 3.0), (0.01, 0.02))
SOLVERS = (solve_cylinder_temperature, solve_sphere_temperature)


def exact_integral(values, start, end):
    """Evaluate exact rational slope/intercept antiderivatives."""
    start, end = Fraction(start), Fraction(end)
    lower, upper = min(start, end), max(start, end)
    total = Fraction(0)
    for i in range(len(KNOTS) - 1):
        t0, t1 = Fraction(KNOTS[i]), Fraction(KNOTS[i + 1])
        left, right = max(lower, t0), min(upper, t1)
        if right <= left:
            continue
        k0, k1 = Fraction(values[i]), Fraction(values[i + 1])
        slope = (k1 - k0) / (t1 - t0)
        intercept = k0 - slope * t0
        total += slope * (right**2 - left**2) / 2 + intercept * (right - left)
    return total if end >= start else -total


def decimal_fraction(value):
    return Decimal(value.numerator) / Decimal(value.denominator)


def radial_fraction(shape, inner, outer, radius):
    """Use direct high-precision log/reciprocal geometry, not production ratios."""
    inner, outer, radius = map(Decimal, (inner, outer, radius))
    if shape == 0:
        return (radius / inner).ln() / (outer / inner).ln()
    return (1 / inner - 1 / radius) / (1 / inner - 1 / outer)


def potential(values, first, second, fraction):
    return (1 - fraction) * decimal_fraction(
        exact_integral(values, KNOTS[0], first)
    ) + (fraction * decimal_fraction(exact_integral(values, KNOTS[0], second)))


def reference_temperature(values, first, second, shape, inner, outer, radius):
    """Invert segment primitives by a 90-digit quadratic formula."""
    with localcontext() as context:
        context.prec = 90
        fraction = radial_fraction(shape, inner, outer, radius)
        target = potential(values, first, second, fraction)
        for i in range(len(KNOTS) - 1):
            t0, t1 = Fraction(KNOTS[i]), Fraction(KNOTS[i + 1])
            base = decimal_fraction(exact_integral(values, KNOTS[0], t0))
            top = decimal_fraction(exact_integral(values, KNOTS[0], t1))
            if target > top:
                continue
            k0, k1 = Fraction(values[i]), Fraction(values[i + 1])
            slope = decimal_fraction((k1 - k0) / (t1 - t0))
            k = decimal_fraction(k0)
            energy = target - base
            offset = 2 * energy / (k + (k * k + 2 * slope * energy).sqrt())
            return float(decimal_fraction(t0) + offset)
    raise AssertionError("Reference potential outside table")


def reference_residual(values, first, second, shape, inner, outer, radius, temperature):
    with localcontext() as context:
        context.prec = 90
        fraction = radial_fraction(shape, inner, outer, radius)
        target = potential(values, first, second, fraction)
        actual = decimal_fraction(exact_integral(values, KNOTS[0], temperature))
        return float(actual - target)


@pytest.mark.parametrize(
    "values,first,second", tuple(itertools.product(FAMILIES, POINTS, POINTS))
)
def test_frozen_radial_profiles(values, first, second):
    material = TabulatedConductivity(KNOTS, values)
    for shape, solver in enumerate(SOLVERS):
        for inner, outer in GEOMETRIES:
            temperatures = []
            for fraction in FRACTIONS:
                radius = inner + (outer - inner) * fraction
                result = solver(
                    first,
                    second,
                    inner_radius_m=inner,
                    outer_radius_m=outer,
                    radius_m=radius,
                    conductivity=material,
                )
                expected = reference_temperature(
                    values, first, second, shape, inner, outer, radius
                )
                assert abs(result.temperature_k - expected) <= 1e-9
                assert abs(result.integral_residual_w_m) <= 1e-8
                assert result.bracket_k[1] - result.bracket_k[0] <= 1e-10
                assert (
                    result.bracket_k[0] <= result.temperature_k <= result.bracket_k[1]
                )
                assert min(first, second) <= result.temperature_k <= max(first, second)
                assert (
                    abs(
                        reference_residual(
                            values,
                            first,
                            second,
                            shape,
                            inner,
                            outer,
                            radius,
                            result.temperature_k,
                        )
                    )
                    <= 1e-8
                )
                if fraction in (0, 1) or first == second:
                    assert result.temperature_k == (second if fraction == 1 else first)
                    assert result.iterations == 0
                temperatures.append(result.temperature_k)
            assert temperatures == sorted(temperatures, reverse=first > second)


@pytest.mark.parametrize("values,low", tuple(itertools.product(FAMILIES, POINTS[:-1])))
@pytest.mark.parametrize("reverse", (False, True))
def test_adjacent_temperatures(values, low, reverse):
    high = math.nextafter(low, math.inf)
    first, second = (high, low) if reverse else (low, high)
    for shape, solver in enumerate(SOLVERS):
        for inner, outer in GEOMETRIES:
            for fraction in FRACTIONS[1:-1]:
                radius = inner + (outer - inner) * fraction
                result = solver(
                    first,
                    second,
                    inner_radius_m=inner,
                    outer_radius_m=outer,
                    radius_m=radius,
                    conductivity=TabulatedConductivity(KNOTS, values),
                )
                expected = reference_temperature(
                    values, first, second, shape, inner, outer, radius
                )
                assert abs(result.temperature_k - expected) <= math.ulp(high)


def reference_power(values, first, second, shape, inner, outer):
    with localcontext() as context:
        context.prec = 90
        integral = decimal_fraction(exact_integral(values, second, first))
        inner, outer = map(Decimal, (inner, outer))
        pi = Decimal(str(math.pi))
        if shape == 0:
            return 2 * pi * Decimal("0.1") * integral / (outer / inner).ln()
        return 4 * pi * integral / (1 / inner - 1 / outer)


@pytest.mark.parametrize("values", FAMILIES)
@pytest.mark.parametrize("first,second", ((250.0, 1000.0), (1000.0, 250.0)))
def test_independent_subdivision_conservation(values, first, second):
    for shape, solver in enumerate(SOLVERS):
        for inner, outer in GEOMETRIES:
            radii = [inner + (outer - inner) * f for f in (0, 0.25, 0.5, 0.75, 1)]
            temperatures = [
                solver(
                    first,
                    second,
                    inner_radius_m=inner,
                    outer_radius_m=outer,
                    radius_m=r,
                    conductivity=TabulatedConductivity(KNOTS, values),
                ).temperature_k
                for r in radii
            ]
            expected = reference_power(values, first, second, shape, inner, outer)
            for i in range(4):
                local = reference_power(
                    values,
                    temperatures[i],
                    temperatures[i + 1],
                    shape,
                    radii[i],
                    radii[i + 1],
                )
                assert abs(local - expected) <= Decimal("1e-6")


@pytest.mark.parametrize("shape", (0, 1))
@pytest.mark.parametrize(
    "inner,outer,radius",
    (
        (1e-200, 3e-200, 2e-200),
        (1e200, 3e200, 2e200),
        (1.0, 1.0 + 4 * math.ulp(1.0), 1.0 + math.ulp(1.0)),
        (1.0, 3.0, math.nextafter(1.0, 3.0)),
        (1.0, 3.0, math.nextafter(3.0, 1.0)),
        (1e-200, 1e200, 1.0),
    ),
)
def test_extreme_geometry_against_independent_inverse(shape, inner, outer, radius):
    values = FAMILIES[-1]
    result = SOLVERS[shape](
        250,
        1000,
        inner_radius_m=inner,
        outer_radius_m=outer,
        radius_m=radius,
        conductivity=TabulatedConductivity(KNOTS, values),
    )
    expected = reference_temperature(values, 250, 1000, shape, inner, outer, radius)
    assert abs(result.temperature_k - expected) <= 1e-9


@pytest.mark.parametrize("shape", (0, 1))
def test_thin_shell_limit(shape):
    errors = []
    for gap in (1e-2, 1e-4, 1e-6):
        inner, outer = 1.0, 1.0 + gap
        radius = inner + (outer - inner) / 4
        result = SOLVERS[shape](
            300,
            600,
            inner_radius_m=inner,
            outer_radius_m=outer,
            radius_m=radius,
            conductivity=TabulatedConductivity((200, 800), (5, 5)),
        )
        planar = 300 + 300 * (radius - inner) / (outer - inner)
        error = abs(result.temperature_k - planar)
        assert error <= 300 * (outer - inner) / inner
        errors.append(error)
    assert errors[2] < errors[1] < errors[0]


@pytest.mark.parametrize("shape", (0, 1))
@pytest.mark.parametrize("radius", (1.0, 1.25, 2.0, 2.75, 3.0))
def test_linear_conductivity_square_root(shape, radius):
    with localcontext() as context:
        context.prec = 90
        f = radial_fraction(shape, 1.0, 3.0, radius)
        expected = float(((1 - f) * 700**2 + f * 400**2).sqrt() - 100)
    result = SOLVERS[shape](
        600,
        300,
        inner_radius_m=1,
        outer_radius_m=3,
        radius_m=radius,
        conductivity=TabulatedConductivity((200, 400, 800), (3, 5, 9)),
    )
    assert abs(result.temperature_k - expected) <= 1e-9
