"""Independent rational contact networks, continuum slabs and transient modes."""

import math
from fractions import Fraction as F

import pytest

from thermalpath import (
    Convection,
    OrthotropicConductivity,
    RectangularGrid,
    RectangularHeater,
    solve_plate,
    solve_transient_plate,
)


def _exact_solve(matrix, rhs):
    rows = [row[:] + [value] for row, value in zip(matrix, rhs, strict=True)]
    for j in range(len(rows)):
        pivot = rows[j][j]
        assert pivot != 0
        rows[j] = [v / pivot for v in rows[j]]
        for i in range(len(rows)):
            if i != j:
                scale = rows[i][j]
                rows[i] = [a - scale * b for a, b in zip(rows[i], rows[j], strict=True)]
    solution = [row[-1] for row in rows]
    assert [
        sum(a * b for a, b in zip(row, solution, strict=True)) for row in matrix
    ] == rhs
    return solution


def rational_contact_case():
    """Derive four internal paths and ten boundary paths without solver helpers."""
    # Widths/heights (1,2), thickness 1/2; kx=(2,4,3,5), ky=(7,2,6,1).
    # Contact R=(1/5,1/3,2/5,3/5) on (01,23,02,13), respectively.
    internal = [
        (0, 1, 1, F(1, 2) / (F(1, 4) + F(1, 5) + F(1, 4))),
        (2, 3, 1, F(1) / (F(1, 6) + F(1, 3) + F(1, 5))),
        (0, 2, 3, F(1, 2) / (F(1, 14) + F(2, 5) + F(1, 6))),
        (1, 3, 3, F(1) / (F(1, 4) + F(3, 5) + F(1))),
    ]
    boundary = [
        (0, 0, "west", F(2), F(300)),
        (2, 0, "west", F(6), F(300)),
        (1, 1, "east", F(2, 3), F(290)),
        (3, 1, "east", F(10, 7), F(290)),
        (2, 3, "north", F(3), F(280)),
        (3, 3, "north", F(1), F(280)),
    ]
    for i, area in enumerate((1, 2, 2, 4)):
        boundary.append((i, None, "broad", F(area, 4), F(295)))
    # Heater 1 W/m2 plus inward south flux 3 W/m2 over areas 1/2 and 1.
    loads = [F(5, 2), F(5), F(2), F(4)]
    matrix = [[F(0) for _ in range(4)] for _ in range(4)]
    rhs = loads[:]
    for a, b, _, g in internal:
        matrix[a][a] += g
        matrix[b][b] += g
        matrix[a][b] -= g
        matrix[b][a] -= g
    for i, _, _, g, temperature in boundary:
        matrix[i][i] += g
        rhs[i] += g * temperature
    return matrix, rhs, loads, internal, boundary


def _inputs():
    return dict(
        west_k=300,
        north_k=280,
        edge_convection={"east": Convection(2, 290)},
        edge_flux_w_m2={"south": -3},
        face_convection=Convection(0.25, 295),
        heaters=[RectangularHeater(0, 3, 0, 3, 9)],
        contact_resistance_m2_k_w={
            (0, 1): F(1, 5),
            (3, 2): F(1, 3),
            (0, 2): F(2, 5),
            (3, 1): F(3, 5),
        },
    )


@pytest.mark.parametrize("backend", ["dense", "sparse"])
def test_exact_rational_steady_temperatures_and_all_powers(backend):
    matrix, rhs, _, internal, boundary = rational_contact_case()
    expected = _exact_solve(matrix, rhs)
    faces = [[F(0)] * 4 for _ in range(4)]
    faces[0][2], faces[1][2] = -F(3, 2), -F(3)
    broad = [F(0)] * 4
    for a, b, side, g in internal:
        faces[a][side] = g * (expected[a] - expected[b])
        faces[b][side - 1] = -faces[a][side]
    for i, side, _, g, temperature in boundary:
        power = g * (expected[i] - temperature)
        if side is None:
            broad[i] = power
        else:
            faces[i][side] = power
    assert [sum(row) + q for row, q in zip(faces, broad, strict=True)] == [1, 2, 2, 4]
    actual = solve_plate(
        RectangularGrid((0, 1, 3), (0, 1, 3), 0.5),
        OrthotropicConductivity((2, 4, 3, 5), (7, 2, 6, 1)),
        **_inputs(),
        backend=backend,
    )
    assert actual.temperatures_k == pytest.approx(
        tuple(map(float, expected)), abs=2e-10, rel=0
    )
    for row, reference in zip(actual.face_powers_w, faces, strict=True):
        assert row == pytest.approx(tuple(map(float, reference)), abs=5e-9, rel=0)
    assert actual.broad_face_powers_w == pytest.approx(
        tuple(map(float, broad)), abs=5e-9, rel=0
    )
    assert abs(actual.balance.imbalance_w) <= 2e-8


@pytest.mark.parametrize("backend", ["dense", "sparse"])
def test_exact_rational_transient_states_and_signed_energies(backend):
    matrix, rhs, loads, internal, boundary = rational_contact_case()
    capacities = list(map(F, (4, 6, 4, 20)))
    old = list(map(F, (310, 320, 315, 305)))
    actual = solve_transient_plate(
        RectangularGrid((0, 1, 3), (0, 1, 3), 0.5),
        OrthotropicConductivity((2, 4, 3, 5), (7, 2, 6, 1)),
        (8, 6, 4, 10),
        tuple(map(float, old)),
        (0, 0.25, 0.75, 1),
        **_inputs(),
        backend=backend,
    )
    for step, dt in enumerate((F(1, 4), F(1, 2), F(1, 4))):
        system, target = [row[:] for row in matrix], rhs[:]
        for i in range(4):
            system[i][i] += capacities[i] / dt
            target[i] += capacities[i] * old[i] / dt
        new = _exact_solve(system, target)
        storage = [c * (b - a) for c, a, b in zip(capacities, old, new, strict=True)]
        source = [dt * p for p in loads]
        reservoir = {name: F(0) for name in ("west", "east", "north", "broad")}
        outward = [F(0)] * 4
        for a, b, _, g in internal:
            energy = dt * g * (new[a] - new[b])
            outward[a] += energy
            outward[b] -= energy
        for i, _, name, g, temperature in boundary:
            energy = dt * g * (temperature - new[i])
            reservoir[name] += energy
            outward[i] -= energy
        assert [
            p - q - s for p, q, s in zip(source, outward, storage, strict=True)
        ] == [0] * 4
        assert sum(source) + sum(reservoir.values()) == sum(storage)
        assert actual.temperatures_k[step + 1] == pytest.approx(
            tuple(map(float, new)), abs=2e-10, rel=0
        )
        ledger = actual.energy_balances[step]
        for data, reference in ((ledger.storage_j, storage), (ledger.source_j, source)):
            assert tuple(data.values()) == pytest.approx(
                tuple(map(float, reference)), abs=5e-9, rel=0
            )
        assert ledger.boundary_j == pytest.approx(
            {k: float(v) for k, v in reservoir.items()}, abs=5e-9, rel=0
        )
        assert max(map(abs, ledger.node_residual_j.values())) <= 5e-9
        assert abs(ledger.imbalance_j) <= 2e-8
        old = new


@pytest.mark.parametrize("backend", ["dense", "sparse"])
@pytest.mark.parametrize("axis", [0, 1])
@pytest.mark.parametrize("subdivisions", [1, 2, 4])
def test_continuum_slab_on_refined_grids(backend, axis, subdivisions):
    edges = tuple(i / subdivisions for i in range(subdivisions)) + tuple(
        1 + 2 * i / subdivisions for i in range(subdivisions + 1)
    )
    _check_slab(edges, axis, backend)


@pytest.mark.parametrize("backend", ["dense", "sparse"])
@pytest.mark.parametrize("axis", [0, 1])
def test_continuum_slab_on_unequal_widths(backend, axis):
    _check_slab((0, 0.25, 1, 1.5, 3), axis, backend)


def _check_slab(edges, axis, backend):
    grid = RectangularGrid(
        edges if axis == 0 else (0, 2), edges if axis == 1 else (0, 2), 0.5
    )
    centers = [(a + b) / 2 for a, b in zip(edges[:-1], edges[1:], strict=True)]
    material = tuple(2 if x < 1 else 4 for x in centers)
    interface = edges.index(1) - 1
    data = dict(west_k=400, east_k=300) if axis == 0 else dict(south_k=400, north_k=300)
    result = solve_plate(
        grid,
        material,
        contact_resistance_m2_k_w={(interface, interface + 1): 0.3},
        backend=backend,
        **data,
    )
    flux = 100 / (1 / 2 + 0.3 + 2 / 4)
    expected = [
        400 - flux * x / 2 if x < 1 else 300 + flux * (3 - x) / 4 for x in centers
    ]
    assert result.temperatures_k == pytest.approx(expected, abs=2e-10, rel=0)
    side = 1 if axis == 0 else 3
    assert all(abs(row[side] - flux) <= 5e-9 for row in result.face_powers_w)
    left = result.temperatures_k[interface] - flux * (1 - centers[interface]) / 2
    right = (
        result.temperatures_k[interface + 1] + flux * (centers[interface + 1] - 1) / 4
    )
    assert left - right == pytest.approx(flux * 0.3, abs=2e-10, rel=0)
    assert abs(result.balance.imbalance_w) <= 2e-8


def temporal_errors(backend):
    """Compare both BE recurrence and continuous time for a fixed spatial model."""
    errors = []
    for steps in (16, 32, 64, 128):
        dt = 2 / steps
        result = solve_transient_plate(
            RectangularGrid((0, 1, 2), (0, 1), 1),
            2,
            2,
            (320, 300),
            tuple(i * dt for i in range(steps + 1)),
            contact_resistance_m2_k_w={(0, 1): 1.5},
            backend=backend,
        )
        for i, row in enumerate(result.temperatures_k):
            amplitude = 10 * (1 + dt / 2) ** (-i)
            assert row == pytest.approx(
                (310 + amplitude, 310 - amplitude), abs=2e-10, rel=0
            )
        assert all(abs(e.imbalance_j) <= 2e-8 for e in result.energy_balances)
        errors.append(abs(result.temperatures_k[-1][0] - (310 + 10 * math.exp(-1))))
    orders = [math.log2(a / b) for a, b in zip(errors[:-1], errors[1:], strict=True)]
    return errors, orders


@pytest.mark.parametrize("backend", ["dense", "sparse"])
def test_contact_mode_time_refinement(backend):
    errors, orders = temporal_errors(backend)
    assert all(0.9 <= order <= 1.1 for order in orders), (errors, orders)
    assert errors[-1] <= 0.02, errors
