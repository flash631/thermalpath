"""Domains, numerical failures and result ownership for enclosure radiation."""

from dataclasses import FrozenInstanceError

import numpy as np
import pytest

from thermalpath import solve_enclosure_radiation


def case():
    return [[300, 500], [1, 1], [0.5, 0.8], [[0, 1], [1, 0]]]


@pytest.mark.parametrize("index", range(4))
@pytest.mark.parametrize("bad", [True, "1", 1j, np.nan, np.inf, -np.inf])
def test_invalid_scalar_entries(index, bad):
    args = case()
    if index == 3:
        args[index][0][0] = bad
    else:
        args[index][0] = bad
    with pytest.raises(ValueError):
        solve_enclosure_radiation(*args)


@pytest.mark.parametrize(
    "index,bad", [(0, 0), (0, -1), (1, 0), (1, -1), (2, 0), (2, -1), (2, 1.1)]
)
def test_invalid_physical_domains(index, bad):
    args = case()
    args[index][0] = bad
    with pytest.raises(ValueError):
        solve_enclosure_radiation(*args)


@pytest.mark.parametrize(
    "index,bad",
    [
        (0, []),
        (0, 300),
        (0, [[300, 500]]),
        (0, [300] * 129),
        (1, [1]),
        (2, [[0.5, 0.8]]),
        (3, [0, 1]),
        (3, [[0, 1], [1]]),
    ],
)
def test_invalid_shapes(index, bad):
    args = case()
    args[index] = bad
    with pytest.raises(ValueError):
        solve_enclosure_radiation(*args)


@pytest.mark.parametrize(
    "factors,match",
    [
        ([[-0.1, 1.1], [1, 0]], "in \\[0, 1\\]"),
        ([[0, 0.9], [1, 0]], "close"),
        ([[0, 1], [0.5, 0.5]], "reciprocity"),
        ([[1, 0], [1e-20, 1]], "reciprocity"),
    ],
)
def test_invalid_view_factors(factors, match):
    args = case()
    args[3] = factors
    with pytest.raises(ValueError, match=match):
        solve_enclosure_radiation(*args)


@pytest.mark.parametrize(
    "index,values",
    [(0, [1e100, 300]), (0, [1e-100, 300]), (1, [1e308, 1e308]), (2, [1e-320, 1e-320])],
)
def test_arithmetic_range_rejection(index, values):
    args = case()
    args[index] = values
    with pytest.raises(ValueError):
        solve_enclosure_radiation(*args)


def test_small_exchange_area_rejected():
    with pytest.raises(ValueError):
        solve_enclosure_radiation(
            [300, 500], [1e-300] * 2, [0.5] * 2, [[1, 1e-100], [1e-100, 1]]
        )


def test_ill_conditioned_reflecting_cavity_rejected():
    with pytest.raises(ValueError, match="condition"):
        solve_enclosure_radiation([300, 500], [1, 1], [1e-11] * 2, [[0, 1], [1, 0]])


def test_failed_solve_rejected(monkeypatch):
    def fail(*args):
        raise np.linalg.LinAlgError("test failure")

    monkeypatch.setattr(np.linalg, "solve", fail)
    with pytest.raises(ValueError, match="linear solve"):
        solve_enclosure_radiation(*case())


@pytest.mark.parametrize("values", [[np.inf, 1], [0, 1], [-1, -2]])
def test_invalid_solver_outputs_rejected(monkeypatch, values):
    monkeypatch.setattr(np.linalg, "solve", lambda *args: np.array(values))
    with pytest.raises(ValueError):
        solve_enclosure_radiation(*case())


def test_result_immutable_and_input_unmodified():
    args = case()
    result = solve_enclosure_radiation(*args)
    assert args == case()
    saved = result.radiosity_w_m2
    args[0][0] = 1000
    assert result.radiosity_w_m2 == saved
    assert isinstance(result.radiosity_w_m2, tuple)
    with pytest.raises(FrozenInstanceError):
        result.total_power_w = 0


def test_one_surface_and_geometry_roundoff_retained():
    result = solve_enclosure_radiation([300], [1], [1], [[1 - 5e-13]])
    assert result.net_power_w[0] > 0
    assert result.total_power_w == result.net_power_w[0]
    assert result.condition_number == 1
    assert result.equation_residual_w_m2 == (0,)
