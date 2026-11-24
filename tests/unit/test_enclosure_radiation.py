"""Two-surface radiation domains, reciprocal geometry and limiting behavior."""

import math

import numpy as np
import pytest

from thermalpath import two_surface_radiation_power

DEFAULTS = {
    "temperature1_k": 600.0,
    "temperature2_k": 300.0,
    "area1_m2": 1.0,
    "area2_m2": 4.0,
    "emissivity1": 0.2,
    "emissivity2": 0.7,
    "view_factor_12": 1.0,
}
INVALID = [True, "1", None, 1j, math.nan, math.inf, -math.inf, 10**400]


def power(**changes):
    return two_surface_radiation_power(**(DEFAULTS | changes))


@pytest.mark.parametrize("key", DEFAULTS)
@pytest.mark.parametrize("value", INVALID)
def test_invalid_scalar(key, value):
    with pytest.raises(ValueError):
        power(**{key: value})


@pytest.mark.parametrize("key", list(DEFAULTS)[:4])
@pytest.mark.parametrize("value", [0, -1])
def test_positive_domains(key, value):
    with pytest.raises(ValueError):
        power(**{key: value})


@pytest.mark.parametrize("key", list(DEFAULTS)[4:])
@pytest.mark.parametrize("value", [-0.001, 1.001])
def test_unit_interval_domains(key, value):
    with pytest.raises(ValueError):
        power(**{key: value})


@pytest.mark.parametrize("disabled", [{"emissivity1": 0}, {"view_factor_12": 0}])
def test_disabled_exchange_still_validates_inputs(disabled):
    with pytest.raises(ValueError):
        power(**(disabled | {"temperature2_k": 0}))
    with pytest.raises(ValueError):
        power(**(disabled | {"area2_m2": 0}))
    with pytest.raises(ValueError):
        power(**(disabled | {"emissivity2": -1}))


@pytest.mark.parametrize("changes", [{}, {"emissivity1": 0}, {"temperature2_k": 600}])
def test_impossible_reciprocity(changes):
    with pytest.raises(ValueError, match="Reciprocity"):
        power(**({"area2_m2": math.nextafter(1, 0)} | changes))


@pytest.mark.parametrize(
    "changes",
    [
        {"emissivity1": 0},
        {"emissivity2": 0},
        {"emissivity1": 0, "emissivity2": 0},
        {"view_factor_12": 0},
        {"temperature2_k": 600},
    ],
)
def test_exact_zero_limits(changes):
    assert power(**changes) == 0


def test_zero_limits_avoid_unneeded_temperature_powers():
    assert power(temperature1_k=1e300, emissivity1=0) == 0
    assert power(temperature1_k=1e300, temperature2_k=1e300) == 0


def test_reversal_reciprocity_area_scaling_and_unchanged_inputs():
    original = DEFAULTS.copy()
    actual = two_surface_radiation_power(**original)
    assert original == DEFAULTS
    assert power(temperature1_k=300, temperature2_k=600) == -actual
    swapped = two_surface_radiation_power(
        300,
        600,
        area1_m2=4,
        area2_m2=1,
        emissivity1=0.7,
        emissivity2=0.2,
        view_factor_12=0.25,
    )
    assert swapped == pytest.approx(-actual, rel=5e-14)
    assert power(area1_m2=8, area2_m2=32) == actual * 8


def test_monotone_emissivity_view_factor_and_black_limit():
    assert power(emissivity1=0.1) < power() < power(emissivity1=0.9)
    assert power(emissivity2=0.1) < power() < power(emissivity2=0.9)
    assert power(view_factor_12=0.1) < power(view_factor_12=0.5) < power()
    black = power(emissivity1=1, emissivity2=1)
    assert black > power()
    assert power(emissivity1=1, emissivity2=1, view_factor_12=0.5) == black / 2


def test_numpy_real_inputs():
    assert power(temperature1_k=np.float64(600), area1_m2=np.int64(1)) == power()


@pytest.mark.parametrize("geometry", [(1, 1, 1), (1, 4, 1), (3, 2, 0.5), (2, 3, 0.25)])
def test_relabeling_both_surfaces_preserves_signed_exchange(geometry):
    a1, a2, f12 = geometry
    actual = power(area1_m2=a1, area2_m2=a2, view_factor_12=f12)
    reversed_power = power(
        temperature1_k=300,
        temperature2_k=600,
        area1_m2=a2,
        area2_m2=a1,
        emissivity1=0.7,
        emissivity2=0.2,
        view_factor_12=a1 * f12 / a2,
    )
    assert reversed_power == pytest.approx(-actual, rel=5e-14, abs=0)


@pytest.mark.parametrize(
    "changes",
    [
        {"area1_m2": 1e-300, "view_factor_12": 1e-100},
        {"area1_m2": 1e-200, "area2_m2": 1e200},
        {"emissivity1": 1e-320},
        {"emissivity2": 1e-320},
        {"area1_m2": 1, "area2_m2": 1, "emissivity1": 1e-308, "emissivity2": 1e-308},
        {"area1_m2": 1e-300, "emissivity1": 1e-100},
        {"temperature1_k": 1e200},
        {"temperature1_k": 1e-90, "temperature2_k": 2e-90},
        {"area1_m2": 1e308, "area2_m2": 1e308},
        {"area1_m2": 1e-320, "temperature1_k": 1, "temperature2_k": 2},
        {
            "area1_m2": 1e300,
            "area2_m2": 1e300,
            "view_factor_12": 1e-320,
            "emissivity1": math.nextafter(1, 0),
        },
    ],
)
def test_arithmetic_range_rejection(changes):
    with pytest.raises(ValueError):
        power(**changes)
