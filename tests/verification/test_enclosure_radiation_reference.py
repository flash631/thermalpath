"""Exact radiosity references independent of the serial-resistance implementation."""

import math
from fractions import Fraction

import pytest

from thermalpath import two_surface_radiation_power

SIGMA = Fraction("5.670374419e-8")
GEOMETRIES = [(1, 1, 1), (1, 4, 1), (3, 2, 0.5), (0.125, 8, 0.25), (2, 3, 0.25)]
TEMPERATURES = [150, 300, 600, 1500]
EMISSIVITIES = [0.2, 0.7, 1]


def number(value):
    """Use exactly the binary input, with an independent decimal constant."""
    return Fraction.from_float(float(value))


def radiosity_reference(t1, t2, a1, a2, e1, e2, f12):
    """Solve emitted-plus-reflected equations by exact 2x2 determinants."""
    t1, t2, a1, a2, e1, e2, f12 = map(number, (t1, t2, a1, a2, e1, e2, f12))
    f21 = a1 * f12 / a2
    f11, f22 = 1 - f12, 1 - f21
    a = 1 - (1 - e1) * f11
    b = -(1 - e1) * f12
    c = -(1 - e2) * f21
    d = 1 - (1 - e2) * f22
    source1, source2 = e1 * SIGMA * t1**4, e2 * SIGMA * t2**4
    determinant = a * d - b * c
    assert determinant > 0
    j1 = (source1 * d - b * source2) / determinant
    j2 = (a * source2 - c * source1) / determinant
    assert j1 == source1 + (1 - e1) * (f11 * j1 + f12 * j2)
    assert j2 == source2 + (1 - e2) * (f21 * j1 + f22 * j2)
    q1 = a1 * (j1 - f11 * j1 - f12 * j2)
    q2 = a2 * (j2 - f21 * j1 - f22 * j2)
    assert q1 + q2 == 0
    return q1, q2


def calculate(t1, t2, a1, a2, e1, e2, f12):
    return two_surface_radiation_power(
        t1,
        t2,
        area1_m2=a1,
        area2_m2=a2,
        emissivity1=e1,
        emissivity2=e2,
        view_factor_12=f12,
    )


@pytest.mark.parametrize("geometry", GEOMETRIES)
@pytest.mark.parametrize("e1", EMISSIVITIES)
@pytest.mark.parametrize("e2", EMISSIVITIES)
@pytest.mark.parametrize("t1", TEMPERATURES)
@pytest.mark.parametrize("t2", TEMPERATURES)
def test_exact_radiosity_grid(geometry, e1, e2, t1, t2):
    a1, a2, f12 = geometry
    q1, q2 = radiosity_reference(t1, t2, a1, a2, e1, e2, f12)
    actual = calculate(t1, t2, a1, a2, e1, e2, f12)
    assert abs(actual - float(q1)) <= 1e-9 + 5e-14 * abs(float(q1))
    assert abs(-actual - float(q2)) <= 1e-9 + 5e-14 * abs(float(q2))
    assert (actual > 0) == (t1 > t2)
    assert (actual < 0) == (t1 < t2)


@pytest.mark.parametrize("geometry", GEOMETRIES)
@pytest.mark.parametrize("emissivities", [(0.2, 0.7), (1, 0.2), (1, 1)])
@pytest.mark.parametrize("direction", [-math.inf, math.inf])
def test_adjacent_temperature_reference(geometry, emissivities, direction):
    t1 = math.nextafter(300.0, direction)
    a1, a2, f12 = geometry
    e1, e2 = emissivities
    q1, _ = radiosity_reference(t1, 300, a1, a2, e1, e2, f12)
    actual = calculate(t1, 300, a1, a2, e1, e2, f12)
    assert actual != 0
    assert actual == pytest.approx(float(q1), rel=5e-14, abs=0)


@pytest.mark.parametrize("small", [1e-3, 1e-6, 1e-12])
@pytest.mark.parametrize("index", [4, 5, 6])
def test_small_exchange_coefficients(small, index):
    args = [600, 300, 1, 4, 0.2, 0.7, 1]
    args[index] = small
    q1, _ = radiosity_reference(*args)
    actual = calculate(*args)
    assert abs(actual - float(q1)) <= 1e-9 + 5e-14 * abs(float(q1))


@pytest.mark.parametrize("e1,e2", [(0.2, 0.7), (1, 0.2), (1, 1)])
def test_large_parallel_planes(e1, e2):
    reference = (
        number(2) * SIGMA * (600**4 - 300**4) / (1 / number(e1) + 1 / number(e2) - 1)
    )
    assert calculate(600, 300, 2, 2, e1, e2, 1) == pytest.approx(
        float(reference), rel=5e-14, abs=1e-9
    )


def test_concentric_spheres_and_black_enclosure_limit():
    # Areas of radii 1 and 2; inner-to-outer view factor is exactly one.
    a1, a2 = 4 * math.pi, 16 * math.pi
    e1, e2 = number(0.2), number(0.7)
    reference = number(a1) * SIGMA * (600**4 - 300**4) / (1 / e1 + (1 / e2 - 1) / 4)
    assert calculate(600, 300, a1, a2, 0.2, 0.7, 1) == pytest.approx(
        float(reference), rel=5e-14, abs=1e-9
    )
    black_outer = number(a1) * number(0.2) * SIGMA * (600**4 - 300**4)
    assert calculate(600, 300, a1, a2, 0.2, 1, 1) == pytest.approx(
        float(black_outer), rel=5e-14, abs=1e-9
    )
