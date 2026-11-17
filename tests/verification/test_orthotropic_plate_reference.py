"""Original rational and modal references without production assembly calls."""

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


def _eliminate(matrix, rhs):
    rows = [row[:] + [value] for row, value in zip(matrix, rhs, strict=True)]
    for column in range(len(rows)):
        divisor = rows[column][column]
        assert divisor != 0
        rows[column] = [value / divisor for value in rows[column]]
        for i in range(len(rows)):
            if i != column:
                factor = rows[i][column]
                rows[i] = [
                    a - factor * b for a, b in zip(rows[i], rows[column], strict=True)
                ]
    solution = [row[-1] for row in rows]
    assert [
        sum(a * b for a, b in zip(row, solution, strict=True)) for row in matrix
    ] == rhs
    return solution


def rational_case():
    """Build unequal cells and both directional resistances using exact fractions."""
    kx, ky = list(map(F, (2, 4, 3, 5))), list(map(F, (7, 2, 6, 1)))
    # Widths 1,2; heights 1,2; thickness 1/2. Full-area heater: 1 W/m2.
    loads = list(map(F, (1, 2, 2, 4)))
    loads[0] += F(3, 2)
    loads[1] += 3
    links = []
    for a, b, side, area, da, db, material in [
        (0, 1, 1, F(1, 2), F(1, 2), F(1), kx),
        (2, 3, 1, F(1), F(1, 2), F(1), kx),
        (0, 2, 3, F(1, 2), F(1, 2), F(1), ky),
        (1, 3, 3, F(1), F(1, 2), F(1), ky),
    ]:
        links.append((a, b, side, area / (da / material[a] + db / material[b])))
    boundaries = [
        (0, 0, "west", kx[0], F(300)),
        (2, 0, "west", 2 * kx[2], F(300)),
        (1, 1, "east", F(1, 2) / (1 / kx[1] + F(1, 2)), F(290)),
        (3, 1, "east", 1 / (1 / kx[3] + F(1, 2)), F(290)),
        (2, 3, "north", ky[2] / 2, F(280)),
        (3, 3, "north", ky[3], F(280)),
    ]
    for i, area in enumerate(map(F, (1, 2, 2, 4))):
        boundaries.append((i, None, "broad", area / 4, F(295)))
    matrix = [[F(0) for _ in range(4)] for _ in range(4)]
    rhs = loads[:]
    for a, b, _, g in links:
        matrix[a][a] += g
        matrix[b][b] += g
        matrix[a][b] -= g
        matrix[b][a] -= g
    for i, _, _, g, temperature in boundaries:
        matrix[i][i] += g
        rhs[i] += g * temperature
    return matrix, rhs, loads, links, boundaries


def _inputs():
    return dict(
        west_k=300,
        north_k=280,
        edge_convection={"east": Convection(2, 290)},
        edge_flux_w_m2={"south": -3},
        face_convection=Convection(0.25, 295),
        heaters=[RectangularHeater(0, 3, 0, 3, 9)],
    )


@pytest.mark.parametrize("backend", ["dense", "sparse"])
def test_rational_steady_temperatures_and_all_face_powers(backend):
    matrix, rhs, _, links, boundaries = rational_case()
    expected = _eliminate(matrix, rhs)
    faces = [[F(0)] * 4 for _ in range(4)]
    faces[0][2], faces[1][2] = -F(3, 2), -F(3)
    broad = [F(0)] * 4
    for a, b, side, g in links:
        faces[a][side] = g * (expected[a] - expected[b])
        faces[b][side - 1] = -faces[a][side]
    for i, side, _, g, temperature in boundaries:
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


@pytest.mark.parametrize("backend", ["dense", "sparse"])
def test_rational_transient_states_and_signed_energies(backend):
    matrix, rhs, loads, links, boundaries = rational_case()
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
        new = _eliminate(system, target)
        storage = [c * (b - a) for c, a, b in zip(capacities, old, new, strict=True)]
        source = [dt * p for p in loads]
        boundary = {name: F(0) for name in ("west", "east", "north", "broad")}
        outgoing = [F(0)] * 4
        for a, b, _, g in links:
            power = dt * g * (new[a] - new[b])
            outgoing[a] += power
            outgoing[b] -= power
        for i, _, name, g, temperature in boundaries:
            energy = dt * g * (temperature - new[i])
            boundary[name] += energy
            outgoing[i] -= energy
        assert [
            p - q - s for p, q, s in zip(source, outgoing, storage, strict=True)
        ] == [0] * 4
        assert sum(source) + sum(boundary.values()) == sum(storage)
        assert actual.temperatures_k[step + 1] == pytest.approx(
            tuple(map(float, new)), abs=2e-10, rel=0
        )
        ledger = actual.energy_balances[step]
        for data, reference in ((ledger.storage_j, storage), (ledger.source_j, source)):
            assert tuple(data.values()) == pytest.approx(
                tuple(map(float, reference)), abs=5e-9, rel=0
            )
        assert ledger.boundary_j == pytest.approx(
            {k: float(v) for k, v in boundary.items()}, abs=5e-9, rel=0
        )
        assert max(map(abs, ledger.node_residual_j.values())) <= 5e-9
        assert abs(ledger.imbalance_j) <= 2e-8
        old = new


@pytest.mark.parametrize("backend", ["dense", "sparse"])
def test_one_cell_normal_conductivity(backend):
    # West G=2*(4*0.5)/1=4; north G=8*(2*0.5)/2=4 W/K.
    result = solve_plate(
        RectangularGrid((0, 2), (0, 4), 0.5),
        OrthotropicConductivity(2, 8),
        west_k=300,
        north_k=320,
        backend=backend,
    )
    assert result.temperatures_k == pytest.approx((310,), abs=2e-10, rel=0)
    assert result.face_powers_w[0] == pytest.approx((40, 0, 0, -40), abs=5e-9, rel=0)


@pytest.mark.parametrize("backend", ["dense", "sparse"])
def test_swap_coordinates_and_material_axes(backend):
    x, y = (0, 1, 3), (0, 2, 3, 5)
    kx, ky = (2, 3, 4, 5, 6, 7), (7, 6, 5, 4, 3, 2)

    def transpose(values):
        return tuple(values[ix + 2 * iy] for ix in range(2) for iy in range(3))

    a = solve_plate(
        RectangularGrid(x, y, 0.5),
        OrthotropicConductivity(kx, ky),
        west_k=300,
        east_k=320,
        south_k=290,
        north_k=310,
        backend=backend,
    )
    b = solve_plate(
        RectangularGrid(y, x, 0.5),
        OrthotropicConductivity(transpose(ky), transpose(kx)),
        west_k=290,
        east_k=310,
        south_k=300,
        north_k=320,
        backend=backend,
    )
    assert b.temperatures_k == pytest.approx(
        transpose(a.temperatures_k), abs=2e-10, rel=0
    )


def spatial_case(nx, ny, backend):
    dx, dy = 2 / nx, 3 / ny
    ax, ay = math.pi / 2, math.pi / 3
    continuous = 2 + 0.1 * (4 * ax * ax + ay * ay)
    discrete = 2 + 0.1 * (
        4 * 4 * math.sin(math.pi / (2 * nx)) ** 2 / dx**2
        + 4 * math.sin(math.pi / (2 * ny)) ** 2 / dy**2
    )
    sinc = math.sin(ax * dx / 2) / (ax * dx / 2) * math.sin(ay * dy / 2) / (ay * dy / 2)
    shape, heaters = [], []
    for iy in range(ny):
        for ix in range(nx):
            mode = math.cos(ax * (ix + 0.5) * dx) * math.cos(ay * (iy + 0.5) * dy)
            shape.append(mode)
            heaters.append(
                RectangularHeater(
                    ix * dx,
                    (ix + 1) * dx,
                    iy * dy,
                    (iy + 1) * dy,
                    dx * dy * (20 + continuous * sinc * mode),
                )
            )
    result = solve_plate(
        RectangularGrid(
            tuple(i * dx for i in range(nx + 1)),
            tuple(i * dy for i in range(ny + 1)),
            0.1,
        ),
        OrthotropicConductivity(4, 1),
        heaters=heaters,
        face_convection=Convection(2, 300),
        backend=backend,
    )
    expected = [310 + continuous * sinc / discrete * v for v in shape]
    discrete_error = max(
        abs(a - b) for a, b in zip(result.temperatures_k, expected, strict=True)
    )
    errors = [a - (310 + v) for a, v in zip(result.temperatures_k, shape, strict=True)]
    return dict(
        discrete_error_k=discrete_error,
        rms_error_k=math.sqrt(math.fsum(e * e for e in errors) / len(errors)),
        max_error_k=max(map(abs, errors)),
    )


@pytest.mark.parametrize("backend", ["dense", "sparse"])
def test_separate_spatial_refinement(backend):
    rows = [spatial_case(nx, ny, backend) for nx, ny in ((8, 6), (16, 12), (32, 24))]
    assert max(row["discrete_error_k"] for row in rows) <= 2e-10
    orders = [
        math.log(a["rms_error_k"] / b["rms_error_k"], 2)
        for a, b in zip(rows[:-1], rows[1:], strict=True)
    ]
    assert all(1.9 <= order <= 2.1 for order in orders)
    assert rows[-1]["max_error_k"] <= 0.01


def temporal_case(steps, backend):
    nx, ny = 6, 4
    dx, dy = 2 / nx, 3 / ny
    shape = [
        math.cos(math.pi * (ix + 0.5) / nx) * math.cos(math.pi * (iy + 0.5) / ny)
        for iy in range(ny)
        for ix in range(nx)
    ]
    rate = (
        4 * 4 * math.sin(math.pi / (2 * nx)) ** 2 / dx**2
        + 4 * math.sin(math.pi / (2 * ny)) ** 2 / dy**2
    ) / 5
    result = solve_transient_plate(
        RectangularGrid(
            tuple(i * dx for i in range(nx + 1)),
            tuple(i * dy for i in range(ny + 1)),
            0.1,
        ),
        OrthotropicConductivity(4, 1),
        5,
        tuple(300 + 10 * v for v in shape),
        tuple(i / steps for i in range(steps + 1)),
        backend=backend,
    )
    expected = [300 + 10 * v * (1 + rate / steps) ** (-steps) for v in shape]
    continuous = [300 + 10 * v * math.exp(-rate) for v in shape]
    return dict(
        discrete_error_k=max(
            abs(a - b) for a, b in zip(result.temperatures_k[-1], expected, strict=True)
        ),
        max_error_k=max(
            abs(a - b)
            for a, b in zip(result.temperatures_k[-1], continuous, strict=True)
        ),
        energy_residual_j=max(abs(e.imbalance_j) for e in result.energy_balances),
    )


@pytest.mark.parametrize("backend", ["dense", "sparse"])
def test_separate_temporal_refinement(backend):
    rows = [temporal_case(steps, backend) for steps in (16, 32, 64, 128)]
    assert max(row["discrete_error_k"] for row in rows) <= 2e-10
    assert max(row["energy_residual_j"] for row in rows) <= 2e-8
    orders = [
        math.log(a["max_error_k"] / b["max_error_k"], 2)
        for a, b in zip(rows[:-1], rows[1:], strict=True)
    ]
    assert all(0.9 <= order <= 1.1 for order in orders)
    # Retain the original 64-step error, independently evaluated with 60-digit
    # arithmetic. It exceeds the original 0.03 K limit; see the D35 record.
    assert rows[2]["max_error_k"] == pytest.approx(0.0374044594347331, abs=2e-10, rel=0)
    assert rows[-1]["max_error_k"] <= 0.03
