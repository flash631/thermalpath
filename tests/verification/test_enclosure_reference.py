"""Independent rational radiosity and analytical enclosure references."""

import itertools
from fractions import Fraction as F

import numpy as np
import pytest

from thermalpath import solve_enclosure_radiation, two_surface_radiation_power

SIGMA = F(5670374419, 10**17)
GEOMETRIES = (
    (
        (1, 2, 3),
        (
            (0, F(1, 2), F(1, 2)),
            (F(1, 4), F(1, 4), F(1, 2)),
            (F(1, 6), F(1, 3), F(1, 2)),
        ),
    ),
    ((1, 1, 1, 1), tuple((F(1, 4),) * 4 for _ in range(4))),
)


def exact_reference(temperatures, areas, emissivities, factors):
    """Eliminate exact radiosity equations without NumPy or production helpers."""
    n = len(areas)
    rows = [
        [F(i == j) - (1 - emissivities[i]) * factors[i][j] for j in range(n)]
        + [emissivities[i] * SIGMA * temperatures[i] ** 4]
        for i in range(n)
    ]
    for col in range(n):
        pivot = next(i for i in range(col, n) if rows[i][col])
        rows[col], rows[pivot] = rows[pivot], rows[col]
        divisor = rows[col][col]
        rows[col] = [x / divisor for x in rows[col]]
        for i in range(n):
            if i != col:
                multiple = rows[i][col]
                rows[i] = [
                    x - multiple * y for x, y in zip(rows[i], rows[col], strict=True)
                ]
    j = [row[-1] for row in rows]
    g = [sum(factors[i][k] * j[k] for k in range(n)) for i in range(n)]
    q = [areas[i] * (j[i] - g[i]) for i in range(n)]
    assert sum(q) == 0
    return j, g, q


def reference_cases():
    """Return the fixed 72-case geometry, load, emissivity and area family."""
    for geometry, profile, surface, scale in itertools.product(
        GEOMETRIES, range(3), range(4), (F(1, 8), F(1), F(8))
    ):
        areas, factors = geometry
        n = len(areas)
        temperatures = (
            [300] * n,
            [300 + 100 * i for i in range(n)],
            [1200 - 150 * i for i in range(n)],
        )[profile]
        emissivities = (
            [F(1)] * n,
            [F(1, 2)] * n,
            [F(1, 10000)] * n,
            [F(1, 5), F(3, 5), F(1), F(2, 5)][:n],
        )[surface]
        yield temperatures, [a * scale for a in areas], emissivities, factors


@pytest.mark.parametrize("case", list(reference_cases()))
def test_exact_rational_family(case):
    j, g, q = exact_reference(*case)
    result = solve_enclosure_radiation(*case)
    for actual, expected in (
        (result.radiosity_w_m2, j),
        (result.irradiation_w_m2, g),
        (result.net_power_w, q),
    ):
        np.testing.assert_allclose(
            actual, list(map(float, expected)), atol=2e-7, rtol=2e-12
        )
    assert abs(result.total_power_w) <= 1e-6
    assert max(map(abs, result.equation_residual_w_m2)) <= 2e-7


def test_weak_emissivity_isolated_surface_has_blackbody_radiosity():
    result = solve_enclosure_radiation([300], [1], [1e-100], [[1]])
    assert result.radiosity_w_m2[0] == pytest.approx(float(SIGMA) * 300**4, rel=2e-15)
    assert result.net_power_w == (0,)
    assert max(map(abs, result.equation_residual_w_m2)) <= 2e-7


def test_black_surfaces_and_permutation():
    t = np.array([300.0, 500.0, 700.0])
    a, f = GEOMETRIES[0]
    f = np.array(f, dtype=float)
    result = solve_enclosure_radiation(t, a, [1] * 3, f)
    black = float(SIGMA) * t**4
    np.testing.assert_allclose(result.radiosity_w_m2, black, rtol=2e-15)
    np.testing.assert_allclose(result.net_power_w, a * (black - f @ black), atol=1e-9)
    permutation = [2, 0, 1]
    permuted = solve_enclosure_radiation(
        t[permutation],
        np.array(a)[permutation],
        [1] * 3,
        f[np.ix_(permutation, permutation)],
    )
    np.testing.assert_allclose(
        permuted.net_power_w, np.array(result.net_power_w)[permutation], atol=1e-9
    )


def test_isolated_surfaces_and_disconnected_cavities():
    result = solve_enclosure_radiation(
        [300, 600, 900], [1, 2, 3], [0.5, 0.2, 1], np.eye(3)
    )
    np.testing.assert_allclose(result.net_power_w, 0, atol=1e-9)
    factors = [[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]]
    result = solve_enclosure_radiation(
        [300, 500, 700, 700], [1] * 4, [0.5] * 4, factors
    )
    reference = float(SIGMA) * (300**4 - 500**4) / 3
    np.testing.assert_allclose(
        result.net_power_w, [reference, -reference, 0, 0], atol=1e-9
    )


def test_two_surface_reduction():
    result = solve_enclosure_radiation(
        [600, 300], [1, 2], [0.3, 0.8], [[0, 1], [0.5, 0.5]]
    )
    reference = two_surface_radiation_power(
        600,
        300,
        area1_m2=1,
        area2_m2=2,
        emissivity1=0.3,
        emissivity2=0.8,
        view_factor_12=1,
    )
    np.testing.assert_allclose(result.net_power_w, [reference, -reference], atol=1e-9)


def test_maximum_size_analytical_rank_one_factors():
    n = 128
    t = np.arange(n) + 300.0
    result = solve_enclosure_radiation(
        t, np.ones(n), np.full(n, 0.5), np.full((n, n), 1 / n)
    )
    black = float(SIGMA) * t**4
    expected_j = 0.5 * (black + black.mean())
    np.testing.assert_allclose(result.radiosity_w_m2, expected_j, atol=1e-9)
    np.testing.assert_allclose(result.irradiation_w_m2, black.mean(), atol=1e-9)
    np.testing.assert_allclose(
        result.net_power_w, 0.5 * (black - black.mean()), atol=1e-9
    )
    assert abs(result.total_power_w) <= 1e-6
