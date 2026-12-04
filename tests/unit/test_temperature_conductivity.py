"""Conductivity table domains, ownership, limits and arithmetic failures."""

import math
from dataclasses import FrozenInstanceError

import numpy as np
import pytest

from thermalpath import (
    TabulatedConductivity,
    conduction_resistance,
    slab_conduction_power,
)

INVALID = [True, "1", None, 1j, math.nan, math.inf, -math.inf, 10**400, 0, -1]


def table():
    return TabulatedConductivity((200, 400, 800), (3, 5, 9))


def power(**changes):
    args = {
        "temperature1_k": 600,
        "temperature2_k": 300,
        "thickness_m": 0.01,
        "area_m2": 0.02,
        "conductivity": table(),
    }
    return slab_conduction_power(**(args | changes))


@pytest.mark.parametrize("value", INVALID)
@pytest.mark.parametrize("field", ["temperatures_k", "conductivities_w_m_k"])
def test_invalid_table_scalars(field, value):
    args = {"temperatures_k": [200, 400], "conductivities_w_m_k": [3, 5]}
    args[field][0] = value
    with pytest.raises(ValueError):
        TabulatedConductivity(**args)


@pytest.mark.parametrize("value", [None, "12", {1: 2, 3: 4}, np.array([1, 2]), [], [1]])
@pytest.mark.parametrize("field", ["temperatures_k", "conductivities_w_m_k"])
def test_invalid_table_sequences(field, value):
    args = {"temperatures_k": [200, 400], "conductivities_w_m_k": [3, 5]}
    args[field] = value
    with pytest.raises(ValueError):
        TabulatedConductivity(**args)


@pytest.mark.parametrize("temperatures", [(300, 200), (200, 200), (200, 400, 300)])
def test_knots_must_be_strictly_ordered(temperatures):
    with pytest.raises(ValueError, match="strictly increasing"):
        TabulatedConductivity(temperatures, (1,) * len(temperatures))


def test_mismatched_and_excessive_counts():
    with pytest.raises(ValueError, match="counts must match"):
        TabulatedConductivity((200, 400), (3, 5, 9))
    with pytest.raises(ValueError, match="1024"):
        TabulatedConductivity(tuple(range(1, 1026)), (1,) * 1025)


def test_copy_immutability_and_numpy_real_scalars():
    temperatures = [np.float64(200), np.int64(400)]
    conductivities = [np.float64(3), np.int64(5)]
    material = TabulatedConductivity(temperatures, conductivities)
    temperatures[0] = 0
    conductivities[0] = 0
    assert material.temperatures_k == (200.0, 400.0)
    assert material.conductivities_w_m_k == (3.0, 5.0)
    assert material.at_temperature(300) == 4
    with pytest.raises(FrozenInstanceError):
        material.temperatures_k = (1, 2)
    with pytest.raises(TypeError):
        material.conductivities_w_m_k[0] = 4


@pytest.mark.parametrize("value", [*INVALID, 199, 801])
def test_invalid_evaluation_and_both_integral_bounds(value):
    material = table()
    with pytest.raises(ValueError):
        material.at_temperature(value)
    with pytest.raises(ValueError):
        material.integral(value, 300)
    with pytest.raises(ValueError):
        material.integral(300, value)
    with pytest.raises(ValueError):
        material.integral(value, value)


@pytest.mark.parametrize(
    "key", ["temperature1_k", "temperature2_k", "thickness_m", "area_m2"]
)
@pytest.mark.parametrize("value", INVALID)
def test_invalid_power_scalars(key, value):
    with pytest.raises(ValueError):
        power(**{key: value})


@pytest.mark.parametrize("material", [None, 1, (3, 5), {200: 3, 400: 5}])
def test_power_requires_table_even_at_equal_temperatures(material):
    with pytest.raises(ValueError, match="TabulatedConductivity"):
        power(conductivity=material, temperature1_k=300)


@pytest.mark.parametrize(
    "changes",
    [
        {"area_m2": 0},
        {"thickness_m": 0},
        {"temperature1_k": 100, "temperature2_k": 100},
    ],
)
def test_equal_temperatures_still_require_valid_inputs(changes):
    with pytest.raises(ValueError):
        power(**({"temperature1_k": 300} | changes))


def test_constant_limit_zero_sign_and_geometry_scaling():
    material = TabulatedConductivity((200, 800), (5, 5))
    expected = (600 - 300) / conduction_resistance(0.01, 5, 0.02)
    assert power(conductivity=material) == expected
    assert power(temperature1_k=300, temperature2_k=300) == 0
    assert power(temperature1_k=300, temperature2_k=600) == -power()
    assert power(area_m2=0.08) == power() * 4
    assert power(thickness_m=0.04) == power() / 4


def test_maximum_table_size_knots_and_additivity():
    material = TabulatedConductivity(tuple(range(1, 1025)), (2,) * 1024)
    assert material.at_temperature(1) == material.at_temperature(1024) == 2
    assert material.integral(1, 1024) == 2046
    assert material.integral(1024, 1) == -2046
    varied = table()
    assert varied.integral(275, 750) == pytest.approx(
        varied.integral(275, 400) + varied.integral(400, 750), rel=5e-14
    )
    assert varied.integral(200, 800) > varied.integral(200, 600) > 0


def test_interpolation_rejects_lost_weight_or_contribution():
    material = TabulatedConductivity((1e-300, 1e300), (1, 2))
    with pytest.raises(ValueError, match="right weight"):
        material.at_temperature(1e-200)
    material = TabulatedConductivity((1, 2), (1e-300, 1e-310))
    with pytest.raises(ValueError, match="weighted conductivity"):
        material.at_temperature(math.nextafter(1, 2))


@pytest.mark.parametrize(
    "temperatures, conductivities, message",
    [
        ((1, 1e300), (1e100, 1e100), "integral segment"),
        ((1e-300, 2e-300), (1e-100, 1e-100), "integral segment"),
        ((1, 2, 3), (1e308, 1e308, 1e308), "exceeds finite float range"),
    ],
)
def test_integral_range_failures(temperatures, conductivities, message):
    material = TabulatedConductivity(temperatures, conductivities)
    with pytest.raises(ValueError, match=message):
        material.integral(temperatures[0], temperatures[-1])


@pytest.mark.parametrize("area, length", [(1e308, 1e-308), (5e-324, 1e308)])
def test_power_range_failures(area, length):
    with pytest.raises(ValueError, match="[Pp]ower"):
        power(area_m2=area, thickness_m=length)


def test_geometry_scaling_avoids_overflowing_area_length_ratio():
    material = TabulatedConductivity((1, 2), (1e-300, 1e-300))
    actual = slab_conduction_power(
        2, 1, area_m2=1e300, thickness_m=1e-100, conductivity=material
    )
    assert actual == pytest.approx(1e100, rel=5e-14)


def test_equal_temperatures_avoid_unneeded_extreme_arithmetic():
    material = TabulatedConductivity((1, 1e308), (1e308, 1e308))
    assert (
        slab_conduction_power(
            1e308, 1e308, area_m2=1e308, thickness_m=5e-324, conductivity=material
        )
        == 0
    )
