"""Independent rational primitives and high-precision quadratic slab inversion."""

import itertools
import math
from decimal import Decimal, localcontext
from fractions import Fraction

import pytest

from thermalpath import TabulatedConductivity, solve_slab_temperature

KNOTS = (250.0, 300.0, 450.0, 700.0, 1000.0)
FAMILIES = (
    (10.0, 10.0, 10.0, 10.0, 10.0),
    (2.0, 4.0, 10.0, 30.0, 50.0),
    (50.0, 30.0, 10.0, 4.0, 2.0),
    (2.0, 40.0, 3.0, 25.0, 10.0),
)
POINTS = (250.0, 275.0, 300.0, 375.0, 450.0, 575.0, 700.0, 850.0, 1000.0)
POSITIONS = (0.0, 0.125, 0.5, 0.875, 1.0)


def exact_integral(values, start, end):
    """Integrate exact slope/intercept primitives using the input floats."""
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
    """Convert a rational value inside the caller's Decimal context."""
    return Decimal(value.numerator) / Decimal(value.denominator)


def reference_temperature(values, first, second, position, length=1.0):
    """Invert exact segment primitives with an 80-digit quadratic formula."""
    fraction = Fraction(position) / Fraction(length)
    potential = (1 - fraction) * exact_integral(values, KNOTS[0], first)
    potential += fraction * exact_integral(values, KNOTS[0], second)
    for i in range(len(KNOTS) - 1):
        t0, t1 = Fraction(KNOTS[i]), Fraction(KNOTS[i + 1])
        base = exact_integral(values, KNOTS[0], t0)
        if potential > exact_integral(values, KNOTS[0], t1):
            continue
        k0, k1 = Fraction(values[i]), Fraction(values[i + 1])
        slope = (k1 - k0) / (t1 - t0)
        with localcontext() as context:
            context.prec = 80
            energy = decimal_fraction(potential - base)
            k = decimal_fraction(k0)
            if slope == 0:
                offset = energy / k
            else:
                a = decimal_fraction(slope)
                offset = ((k * k + 2 * a * energy).sqrt() - k) / a
            return float(decimal_fraction(t0) + offset)
    raise AssertionError("Reference potential outside the table")


@pytest.mark.parametrize(
    "values, first, second", tuple(itertools.product(FAMILIES, POINTS, POINTS))
)
def test_frozen_quadratic_inverse(values, first, second):
    material = TabulatedConductivity(KNOTS, values)
    temperatures = []
    for position in POSITIONS:
        result = solve_slab_temperature(
            first, second, position_m=position, thickness_m=1, conductivity=material
        )
        reference = reference_temperature(values, first, second, position)
        assert abs(result.temperature_k - reference) <= 1e-9
        assert abs(result.integral_residual_w_m) <= 1e-8
        assert result.bracket_k[1] - result.bracket_k[0] <= 1e-10
        assert min(first, second) <= result.temperature_k <= max(first, second)
        assert result.bracket_k[0] <= result.temperature_k <= result.bracket_k[1]
        if position == 0 or position == 1 or first == second:
            assert result.temperature_k == reference
            assert result.iterations == 0
        temperatures.append(result.temperature_k)
    assert temperatures == sorted(temperatures, reverse=first > second)


@pytest.mark.parametrize("values, low", tuple(itertools.product(FAMILIES, POINTS[:-1])))
@pytest.mark.parametrize("reverse", (False, True))
def test_adjacent_temperature_inverse(values, low, reverse):
    high = math.nextafter(low, math.inf)
    first, second = (high, low) if reverse else (low, high)
    for position in POSITIONS[1:-1]:
        result = solve_slab_temperature(
            first,
            second,
            position_m=position,
            thickness_m=1,
            conductivity=TabulatedConductivity(KNOTS, values),
        )
        reference = reference_temperature(values, first, second, position)
        assert abs(result.temperature_k - reference) <= math.ulp(high)


@pytest.mark.parametrize("values", FAMILIES)
@pytest.mark.parametrize("first,second", ((250.0, 1000.0), (1000.0, 250.0)))
def test_constant_power_from_independent_segment_integrals(values, first, second):
    length, area = 0.01, 0.02
    positions = tuple(length * f for f in (0, 0.25, 0.5, 0.75, 1))
    temperatures = [
        solve_slab_temperature(
            first,
            second,
            position_m=x,
            thickness_m=length,
            conductivity=TabulatedConductivity(KNOTS, values),
        ).temperature_k
        for x in positions
    ]
    expected = exact_integral(values, second, first) * Fraction(area) / Fraction(length)
    for i in range(4):
        local = exact_integral(values, temperatures[i + 1], temperatures[i])
        local *= Fraction(area) / (Fraction(positions[i + 1]) - Fraction(positions[i]))
        assert abs(float(local - expected)) <= 1e-6


@pytest.mark.parametrize("position", (0.0, 0.1, 0.4, 0.9, 1.0))
def test_linear_k_square_root_solution(position):
    # k(T)=1+T/100. U(T) differs from (T+100)^2/200 only by a constant.
    result = solve_slab_temperature(
        600,
        300,
        position_m=position,
        thickness_m=1,
        conductivity=TabulatedConductivity((200, 400, 800), (3, 5, 9)),
    )
    reference = math.sqrt((1 - position) * 700**2 + position * 400**2) - 100
    assert abs(result.temperature_k - reference) <= 1e-9
