"""Radial conduction domains, analytical limits and floating-point range."""

import math
import sys

import pytest

from thermalpath import (
    TabulatedConductivity,
    cylinder_conduction_power,
    slab_conduction_power,
    sphere_conduction_power,
)

TABLE = TabulatedConductivity((250, 1000), (10, 10))
FUNCTIONS = (cylinder_conduction_power, sphere_conduction_power)
INVALID = (0, -1, math.inf, -math.inf, math.nan, True, "1", 1j, None)


def arguments(function):
    result = {"inner_radius_m": 1.0, "outer_radius_m": 2.0, "conductivity": TABLE}
    if function is cylinder_conduction_power:
        result["length_m"] = 3.0
    return result


@pytest.mark.parametrize("function", FUNCTIONS)
def test_constant_conductivity_and_reversal(function):
    kwargs = arguments(function)
    expected = 2 * math.pi * 3 * 10 * 100 / math.log(2)
    if function is sphere_conduction_power:
        expected = 4 * math.pi * 2 * 10 * 100
    power = function(400, 300, **kwargs)
    assert power == pytest.approx(expected, rel=5e-15)
    assert function(300, 400, **kwargs) == -power
    assert function(300, 300, **kwargs) == 0


@pytest.mark.parametrize("function", FUNCTIONS)
@pytest.mark.parametrize("field", ("inner_radius_m", "outer_radius_m"))
@pytest.mark.parametrize("value", INVALID)
def test_invalid_radii_even_at_equal_temperatures(function, field, value):
    kwargs = arguments(function)
    kwargs[field] = value
    with pytest.raises(ValueError):
        function(300, 300, **kwargs)


@pytest.mark.parametrize("value", INVALID)
def test_invalid_cylinder_length_even_at_equal_temperatures(value):
    kwargs = arguments(cylinder_conduction_power)
    kwargs["length_m"] = value
    with pytest.raises(ValueError):
        cylinder_conduction_power(300, 300, **kwargs)


@pytest.mark.parametrize("function", FUNCTIONS)
@pytest.mark.parametrize("outer", (0.5, 1.0))
def test_radius_order(function, outer):
    kwargs = arguments(function)
    kwargs["outer_radius_m"] = outer
    with pytest.raises(ValueError, match="must exceed"):
        function(300, 300, **kwargs)


@pytest.mark.parametrize("function", FUNCTIONS)
@pytest.mark.parametrize("temperature", (*INVALID, 249, 1001))
@pytest.mark.parametrize("side", (0, 1))
def test_invalid_temperatures(function, temperature, side):
    pair = [300, 300]
    pair[side] = temperature
    with pytest.raises(ValueError):
        function(*pair, **arguments(function))


@pytest.mark.parametrize("function", FUNCTIONS)
@pytest.mark.parametrize("value", (None, 10.0, {"k": 10}))
def test_invalid_table_even_at_equal_temperatures(function, value):
    kwargs = arguments(function)
    kwargs["conductivity"] = value
    with pytest.raises(ValueError, match="TabulatedConductivity"):
        function(300, 300, **kwargs)


@pytest.mark.parametrize("function", FUNCTIONS)
@pytest.mark.parametrize("scale", (0.125, 8.0))
def test_radius_scale_laws(function, scale):
    kwargs = arguments(function)
    original = function(700, 300, **kwargs)
    kwargs["inner_radius_m"] *= scale
    kwargs["outer_radius_m"] *= scale
    expected = original if function is cylinder_conduction_power else original * scale
    assert function(700, 300, **kwargs) == pytest.approx(expected, rel=5e-15)


def test_cylinder_length_scaling():
    kwargs = arguments(cylinder_conduction_power)
    original = cylinder_conduction_power(700, 300, **kwargs)
    kwargs["length_m"] *= 8
    assert cylinder_conduction_power(700, 300, **kwargs) == original * 8


@pytest.mark.parametrize("function", FUNCTIONS)
def test_thin_wall_limit(function):
    errors = []
    for thickness_ratio in (1e-2, 1e-4, 1e-6):
        kwargs = arguments(function)
        kwargs["outer_radius_m"] = 1 + thickness_ratio
        thickness = kwargs["outer_radius_m"] - 1
        area = 6 * math.pi if function is cylinder_conduction_power else 4 * math.pi
        slab = slab_conduction_power(
            700, 300, thickness_m=thickness, area_m2=area, conductivity=TABLE
        )
        error = abs(function(700, 300, **kwargs) / slab - 1)
        assert error <= thickness / kwargs["inner_radius_m"]
        errors.append(error)
    assert errors[0] > errors[1] > errors[2] > 0


@pytest.mark.parametrize("function", FUNCTIONS)
def test_integral_range_error_is_retained(function):
    kwargs = arguments(function)
    kwargs["conductivity"] = TabulatedConductivity((250, 1000), (1e308, 1e308))
    with pytest.raises(ValueError, match="integral segment"):
        function(1000, 250, **kwargs)


@pytest.mark.parametrize("function", FUNCTIONS)
def test_final_power_overflow(function):
    kwargs = arguments(function)
    if function is cylinder_conduction_power:
        kwargs["length_m"] = sys.float_info.max
    else:
        kwargs.update(inner_radius_m=1e308, outer_radius_m=sys.float_info.max)
    with pytest.raises(ValueError, match="Radial power exceeds"):
        function(1000, 250, **kwargs)


@pytest.mark.parametrize("function", FUNCTIONS)
def test_final_nonzero_power_lost_to_zero(function):
    tiny = math.ulp(0.0)
    kwargs = arguments(function)
    kwargs["conductivity"] = TabulatedConductivity((1, 2), (1e-100, 1e-100))
    if function is cylinder_conduction_power:
        kwargs["length_m"] = tiny
    else:
        kwargs.update(inner_radius_m=tiny, outer_radius_m=2 * tiny)
    with pytest.raises(ValueError, match="radial power magnitude"):
        function(2, 1, **kwargs)
