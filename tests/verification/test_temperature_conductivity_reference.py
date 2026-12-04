"""Independent rational antiderivatives for temperature-dependent conduction."""

import itertools
import math
from fractions import Fraction

import pytest

from thermalpath import TabulatedConductivity, slab_conduction_power

KNOTS = (250.0, 300.0, 450.0, 700.0, 1000.0)
FAMILIES = (
    (10.0, 10.0, 10.0, 10.0, 10.0),
    (2.0, 4.0, 10.0, 30.0, 50.0),
    (50.0, 30.0, 10.0, 4.0, 2.0),
    (2.0, 40.0, 3.0, 25.0, 10.0),
)
POINTS = (250.0, 275.0, 300.0, 375.0, 450.0, 575.0, 700.0, 850.0, 1000.0)
GEOMETRIES = ((1.0, 1.0), (0.01, 0.002), (2.0, 0.5))


def exact_integral(knots, values, start, end):
    """Integrate slope/intercept primitives with exact input-float arithmetic."""
    start, end = Fraction(start), Fraction(end)
    lower, upper = min(start, end), max(start, end)
    total = Fraction(0)
    for i in range(len(knots) - 1):
        t0, t1 = Fraction(knots[i]), Fraction(knots[i + 1])
        a, b = max(lower, t0), min(upper, t1)
        if b <= a:
            continue
        k0, k1 = Fraction(values[i]), Fraction(values[i + 1])
        slope = (k1 - k0) / (t1 - t0)
        intercept = k0 - slope * t0
        total += slope * (b * b - a * a) / 2 + intercept * (b - a)
    return total if end >= start else -total


def exact_value(knots, values, temperature):
    """Evaluate an independent rational line equation on its containing segment."""
    for i in range(len(knots) - 1):
        if knots[i] <= temperature <= knots[i + 1]:
            slope = (Fraction(values[i + 1]) - Fraction(values[i])) / (
                Fraction(knots[i + 1]) - Fraction(knots[i])
            )
            return Fraction(values[i]) + slope * (
                Fraction(temperature) - Fraction(knots[i])
            )
    raise AssertionError("Reference temperature outside the prescribed test table")


@pytest.mark.parametrize(
    "values, temperature", tuple(itertools.product(FAMILIES, POINTS))
)
def test_exact_interpolation(values, temperature):
    actual = TabulatedConductivity(KNOTS, values).at_temperature(temperature)
    reference = float(exact_value(KNOTS, values, temperature))
    assert abs(actual - reference) <= 5e-14 * abs(reference)


@pytest.mark.parametrize(
    "values, start, end", tuple(itertools.product(FAMILIES, POINTS, POINTS))
)
def test_exact_integral(values, start, end):
    actual = TabulatedConductivity(KNOTS, values).integral(start, end)
    reference = float(exact_integral(KNOTS, values, start, end))
    assert abs(actual - reference) <= 1e-10 + 5e-14 * abs(reference)
    if start == end:
        assert actual == 0


@pytest.mark.parametrize(
    "values, t1, t2, geometry",
    tuple(itertools.product(FAMILIES, POINTS, POINTS, GEOMETRIES)),
)
def test_exact_power(values, t1, t2, geometry):
    area, length = geometry
    reference = float(
        exact_integral(KNOTS, values, t2, t1) * Fraction(area) / Fraction(length)
    )
    actual = slab_conduction_power(
        t1,
        t2,
        area_m2=area,
        thickness_m=length,
        conductivity=TabulatedConductivity(KNOTS, values),
    )
    assert abs(actual - reference) <= 1e-10 + 5e-14 * abs(reference)
    if t1 == t2:
        assert actual == 0


@pytest.mark.parametrize(
    "values, start", tuple(itertools.product(FAMILIES, POINTS[:-1]))
)
def test_adjacent_temperatures_without_absolute_floor(values, start):
    end = math.nextafter(start, math.inf)
    material = TabulatedConductivity(KNOTS, values)
    reference = exact_integral(KNOTS, values, start, end)
    actual = material.integral(start, end)
    assert reference > 0 and actual > 0
    assert abs(actual - float(reference)) <= 5e-14 * float(reference)
    power_reference = float(reference * Fraction(0.01) / Fraction(0.002))
    power = slab_conduction_power(
        end, start, area_m2=0.01, thickness_m=0.002, conductivity=material
    )
    assert abs(power - power_reference) <= 5e-14 * power_reference


@pytest.mark.parametrize("values", FAMILIES)
@pytest.mark.parametrize(
    "start, end", [(251.125, 299.9), (333.3, 499.25), (701.1, 999.9)]
)
def test_off_center_bounds_against_exact_float_reference(values, start, end):
    material = TabulatedConductivity(KNOTS, values)
    for temperature in (start, end):
        reference = float(exact_value(KNOTS, values, temperature))
        assert (
            abs(material.at_temperature(temperature) - reference) <= 5e-14 * reference
        )
    reference_integral = exact_integral(KNOTS, values, start, end)
    assert abs(material.integral(start, end) - float(reference_integral)) <= (
        1e-10 + 5e-14 * float(reference_integral)
    )
    reference_power = float(reference_integral * Fraction(0.01) / Fraction(0.002))
    actual = slab_conduction_power(
        end, start, area_m2=0.01, thickness_m=0.002, conductivity=material
    )
    assert abs(actual - reference_power) <= 1e-10 + 5e-14 * reference_power


@pytest.mark.parametrize(
    "values", [(1e300, 1), (1, 1e300), (1e-200, 1e200), (1e200, 1e-200)]
)
@pytest.mark.parametrize("temperature", [math.nextafter(1, 2), math.nextafter(2, 1)])
def test_extreme_contrasts_near_knots(values, temperature):
    reference = float(exact_value((1, 2), values, temperature))
    actual = TabulatedConductivity((1, 2), values).at_temperature(temperature)
    assert abs(actual - reference) <= 5e-14 * reference


def test_linear_conductivity_analytical_primitive():
    # k(T)=1+T/100, whose primitive is T+T^2/200.
    material = TabulatedConductivity((200, 400, 800), (3, 5, 9))
    t1, t2 = Fraction(600), Fraction(300)
    integral = (t1 + t1**2 / 200) - (t2 + t2**2 / 200)
    assert material.integral(300, 600) == float(integral) == 1650
    assert (
        slab_conduction_power(
            600, 300, area_m2=0.02, thickness_m=0.01, conductivity=material
        )
        == 3300
    )
