"""Directional conductivity domains, compatibility and solver interactions."""

from dataclasses import FrozenInstanceError

import pytest

from thermalpath import (
    Convection,
    OrthotropicConductivity,
    RectangularGrid,
    solve_plate,
    solve_transient_plate,
    transient_networks,
)


@pytest.mark.parametrize("axis", ["kx_w_m_k", "ky_w_m_k"])
@pytest.mark.parametrize(
    "bad",
    [
        0,
        -1,
        True,
        None,
        "2",
        b"2",
        float("inf"),
        float("nan"),
        [],
        [0],
        [True],
        [[2]],
        ["2"],
        [float("nan")],
        {0: 2},
    ],
)
def test_invalid_component(axis, bad):
    values = dict(kx_w_m_k=2, ky_w_m_k=3)
    values[axis] = bad
    with pytest.raises(ValueError):
        OrthotropicConductivity(**values)


def test_components_are_copied_and_immutable():
    x = [2, 3]
    y = [4, 5]
    material = OrthotropicConductivity(x, y)
    x[0] = 90
    y[1] = 80
    assert material.kx_w_m_k == (2, 3)
    assert material.ky_w_m_k == (4, 5)
    with pytest.raises(FrozenInstanceError):
        material.kx_w_m_k = 7


@pytest.mark.parametrize("backend", ["dense", "sparse"])
@pytest.mark.parametrize("values", [3, [2, 4, 3, 5]])
def test_isotropic_equivalence_is_exact(backend, values):
    grid = RectangularGrid((0, 1, 3), (0, 1, 3), 0.5)
    data = dict(
        west_k=300,
        north_k=310,
        edge_flux_w_m2={"south": -2},
        edge_convection={"east": Convection(2, 290)},
        face_convection=Convection(0.25, 295),
        backend=backend,
    )
    material = OrthotropicConductivity(values, values)
    assert solve_plate(grid, material, **data) == solve_plate(grid, values, **data)
    assert solve_transient_plate(grid, material, 4, 320, (0, 0.5, 1), **data) == (
        solve_transient_plate(grid, values, 4, 320, (0, 0.5, 1), **data)
    )


@pytest.mark.parametrize("axis", [0, 1])
@pytest.mark.parametrize("transient", [False, True])
def test_component_grid_length(axis, transient):
    components = [2, 3]
    components[axis] = [2]
    material = OrthotropicConductivity(*components)
    grid = RectangularGrid((0, 1, 2), (0, 1), 1)
    with pytest.raises(ValueError, match="one value per cell"):
        if transient:
            solve_transient_plate(grid, material, 2, 300, (0, 1))
        else:
            solve_plate(grid, material, west_k=300)


@pytest.mark.parametrize("backend", ["dense", "sparse"])
@pytest.mark.parametrize("axis", [0, 1])
def test_mixed_scalar_and_sequence_and_constant_field(axis, backend):
    components = [2, 3]
    components[axis] = [2, 4, 6, 8]
    grid = RectangularGrid((0, 1, 3), (0, 2, 3), 0.5)
    material = OrthotropicConductivity(*components)
    result = solve_plate(grid, material, north_k=310, backend=backend)
    assert result.temperatures_k == pytest.approx([310] * 4, abs=2e-10, rel=0)
    history = solve_transient_plate(
        grid, material, 5, 310, (0, 0.5, 1), backend=backend
    )
    for row in history.temperatures_k:
        assert row == pytest.approx([310] * 4, abs=2e-10, rel=0)


def test_unanchored_and_nonpositive_temperature_guards():
    grid = RectangularGrid((0, 1), (0, 1), 1)
    material = OrthotropicConductivity(2, 3)
    with pytest.raises(ValueError, match="nonunique"):
        solve_plate(grid, material)
    with pytest.raises(ValueError):
        solve_transient_plate(grid, material, 1, 1, (0, 1), edge_flux_w_m2={"north": 2})


@pytest.mark.parametrize("axis", [0, 1])
@pytest.mark.parametrize("values", [(5e-324, 1), (4e-309, 5e-309)])
def test_directional_resistance_range(axis, values):
    edges = (0, 1, 2)
    grid = RectangularGrid(
        edges if axis == 0 else (0, 1), edges if axis == 1 else (0, 1), 1
    )
    components = [2, 3]
    components[axis] = values
    with pytest.raises(ValueError, match="face resistance factor"):
        solve_plate(
            grid,
            OrthotropicConductivity(*components),
            **({"east_k": 300} if axis == 0 else {"north_k": 300}),
        )


def test_sparse_reuse_remains_local_and_consecutive(monkeypatch):
    original = transient_networks.splu
    calls = []

    def record(matrix):
        calls.append(matrix.shape)
        return original(matrix)

    monkeypatch.setattr(transient_networks, "splu", record)
    grid = RectangularGrid((0, 1, 2), (0, 1, 2), 1)
    for material in (OrthotropicConductivity(2, 3), OrthotropicConductivity(4, 3)):
        solve_transient_plate(
            grid,
            material,
            4,
            (300, 310, 320, 330),
            (0, 0.25, 0.5, 1, 1.25),
            backend="sparse",
        )
    assert calls == [(4, 4)] * 6
