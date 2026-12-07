"""Independent exact integrals and high-precision radial geometry references."""

import itertools
import math
from decimal import Decimal, localcontext
from fractions import Fraction
from functools import lru_cache

import pytest

from thermalpath import (
    TabulatedConductivity,
    cylinder_conduction_power,
    sphere_conduction_power,
)

KNOTS = (250.0, 300.0, 450.0, 700.0, 1000.0)
FAMILIES = (
    (10.0, 10.0, 10.0, 10.0, 10.0),
    (2.0, 4.0, 10.0, 30.0, 50.0),
    (50.0, 30.0, 10.0, 4.0, 2.0),
    (2.0, 40.0, 3.0, 25.0, 10.0),
)
POINTS = (250.0, 275.0, 300.0, 375.0, 450.0, 575.0, 700.0, 850.0, 1000.0)
GEOMETRIES = (
    (0.01, 0.02, 0.1),
    (1.0, 3.0, 2.0),
    (1.0, math.nextafter(1.0, math.inf), 1.0),
    (1e-200, 2e-200, 3e-200),
    (1e200, 2e200, 3e200),
    (1e-200, 1e200, 1.0),
)
SHAPES = ("cylinder", "sphere")


@lru_cache(maxsize=1)
def decimal_pi():
    """Evaluate Machin's identity independently of the production pi constant."""
    with localcontext() as context:
        context.prec = 100

        def arctangent(x):
            power = x
            total = x
            for index in range(1, 1000):
                power *= -x * x
                updated = total + power / (2 * index + 1)
                if updated == total:
                    return total
                total = updated
            raise AssertionError("Reference arctangent did not converge")

        return 16 * arctangent(Decimal(1) / 5) - 4 * arctangent(Decimal(1) / 239)


def exact_integral(knots, values, start, end):
    """Integrate slope/intercept primitives using exact input-float fractions."""
    start, end = Fraction(start), Fraction(end)
    lower, upper = sorted((start, end))
    total = Fraction(0)
    for index in range(len(knots) - 1):
        t0, t1 = Fraction(knots[index]), Fraction(knots[index + 1])
        low, high = max(lower, t0), min(upper, t1)
        if high <= low:
            continue
        k0, k1 = Fraction(values[index]), Fraction(values[index + 1])
        slope = (k1 - k0) / (t1 - t0)
        intercept = k0 - slope * t0
        total += slope * (high**2 - low**2) / 2 + intercept * (high - low)
    return total if end >= start else -total


def reference_power(shape, knots, values, inner_t, outer_t, geometry):
    """Use a separate high-precision geometric resistance and exact integral."""
    integral = exact_integral(knots, values, outer_t, inner_t)
    with localcontext() as context:
        context.prec = 90
        inner, outer, length = map(Decimal, geometry)
        value = Decimal(integral.numerator) / Decimal(integral.denominator)
        if shape == "cylinder":
            resistance = (outer / inner).ln() / (2 * decimal_pi() * length)
        else:
            resistance = (1 / inner - 1 / outer) / (4 * decimal_pi())
        return float(value / resistance)


def actual_power(shape, values, inner_t, outer_t, geometry, knots=KNOTS):
    inner, outer, length = geometry
    arguments = {
        "inner_radius_m": inner,
        "outer_radius_m": outer,
        "conductivity": TabulatedConductivity(knots, values),
    }
    if shape == "cylinder":
        return cylinder_conduction_power(inner_t, outer_t, length_m=length, **arguments)
    return sphere_conduction_power(inner_t, outer_t, **arguments)


@pytest.mark.parametrize(
    "shape,values,inner_t,outer_t,geometry",
    tuple(itertools.product(SHAPES, FAMILIES, POINTS, POINTS, GEOMETRIES)),
)
def test_independent_radial_powers(shape, values, inner_t, outer_t, geometry):
    actual = actual_power(shape, values, inner_t, outer_t, geometry)
    reference = reference_power(shape, KNOTS, values, inner_t, outer_t, geometry)
    if inner_t == outer_t:
        assert actual == 0
    else:
        assert abs(actual / reference - 1) <= 8e-14


@pytest.mark.parametrize(
    "shape,values,temperature,direction,geometry",
    tuple(itertools.product(SHAPES, FAMILIES, POINTS[:-1], (-1, 1), GEOMETRIES)),
)
def test_adjacent_temperatures(shape, values, temperature, direction, geometry):
    pair = (temperature, math.nextafter(temperature, math.inf))
    inner_t, outer_t = pair if direction == 1 else pair[::-1]
    actual = actual_power(shape, values, inner_t, outer_t, geometry)
    reference = reference_power(shape, KNOTS, values, inner_t, outer_t, geometry)
    assert abs(actual / reference - 1) <= 8e-14


@pytest.mark.parametrize("shape", SHAPES)
def test_subnormal_power_within_one_ulp(shape):
    tiny = math.ulp(0.0)
    geometry = (tiny, 2 * tiny, tiny)
    actual = actual_power(shape, (1.0, 1.0), 2.0, 1.0, geometry, (1.0, 2.0))
    reference = reference_power(shape, (1.0, 2.0), (1.0, 1.0), 2.0, 1.0, geometry)
    assert 0 < actual < 1e-307
    assert abs(actual - reference) <= math.ulp(reference)


@pytest.mark.parametrize("shape", SHAPES)
def test_constant_conductivity_subdivision(shape):
    inner, middle, outer, length = 0.01, 0.017, 0.03, 0.2
    with localcontext() as context:
        context.prec = 90
        ri, rm, ro = map(Decimal, (inner, middle, outer))
        if shape == "cylinder":
            fraction = (rm / ri).ln() / (ro / ri).ln()
        else:
            fraction = (1 / ri - 1 / rm) / (1 / ri - 1 / ro)
        middle_t = float(Decimal(700) - 400 * fraction)
    values = (10.0,) * 5
    reference = reference_power(shape, KNOTS, values, 700, 300, (inner, outer, length))
    for t1, t2, r1, r2 in (
        (700, middle_t, inner, middle),
        (middle_t, 300, middle, outer),
    ):
        actual = actual_power(shape, values, t1, t2, (r1, r2, length))
        assert abs(actual / reference - 1) <= 8e-14
