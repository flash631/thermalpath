"""Contact input domains, compatibility, limits and sparse reuse boundaries."""

from fractions import Fraction

import pytest

from thermalpath import (
    Convection,
    OrthotropicConductivity,
    RectangularGrid,
    solve_plate,
    solve_transient_plate,
    transient_networks,
)


def _solve(grid, contacts, transient, **kwargs):
    if transient:
        return solve_transient_plate(
            grid, 2, 4, 310, (0, 0.5, 1), contact_resistance_m2_k_w=contacts, **kwargs
        )
    return solve_plate(grid, 2, contact_resistance_m2_k_w=contacts, **kwargs)


@pytest.mark.parametrize("transient", [False, True])
@pytest.mark.parametrize(
    "bad",
    [
        [],
        1,
        "contact",
        {(0,): 1},
        {(0, 1, 2): 1},
        {"01": 1},
        {(True, 1): 1},
        {(0, 1.0): 1},
        {(0, "1"): 1},
        {(-1, 0): 1},
        {(0, 4): 1},
        {(0, 0): 1},
        {(0, 3): 1},
        {(1, 2): 1},
        {(0, 1): 1, (1, 0): 1},
        {(0, 1): 0, (1, 0): 0},
    ],
)
def test_invalid_mapping_or_face(bad, transient):
    grid = RectangularGrid((0, 1, 2), (0, 1, 2), 1)
    with pytest.raises(ValueError):
        _solve(grid, bad, transient, west_k=300)


@pytest.mark.parametrize("transient", [False, True])
@pytest.mark.parametrize(
    "bad",
    [
        -1,
        True,
        None,
        "1",
        [],
        float("inf"),
        float("nan"),
        Fraction(1, 10**400),
        10**400,
    ],
)
def test_invalid_resistance(bad, transient):
    grid = RectangularGrid((0, 1, 2), (0, 1), 1)
    with pytest.raises(ValueError, match="contact resistance"):
        _solve(grid, {(0, 1): bad}, transient, west_k=300)


@pytest.mark.parametrize("backend", ["dense", "sparse"])
@pytest.mark.parametrize("material", [2, (2, 4, 3, 5), OrthotropicConductivity(2, 7)])
def test_omitted_empty_and_zero_contact_are_exactly_compatible(backend, material):
    grid = RectangularGrid((0, 1, 3), (0, 1, 3), 0.5)
    data = dict(
        west_k=300,
        north_k=310,
        edge_flux_w_m2={"south": -2},
        edge_convection={"east": Convection(2, 290)},
        face_convection=Convection(0.25, 295),
        backend=backend,
    )
    steady = solve_plate(grid, material, **data)
    transient = solve_transient_plate(grid, material, 4, 320, (0, 0.5, 1), **data)
    for contact in (None, {}, {(1, 0): 0, (0, 2): -0.0, (2, 3): 0, (3, 1): 0}):
        assert steady == solve_plate(
            grid, material, contact_resistance_m2_k_w=contact, **data
        )
        assert transient == solve_transient_plate(
            grid,
            material,
            4,
            320,
            (0, 0.5, 1),
            contact_resistance_m2_k_w=contact,
            **data,
        )


@pytest.mark.parametrize("transient", [False, True])
def test_pair_orientation_and_input_nonmutation(transient):
    grid = RectangularGrid((0, 1, 2), (0, 1), 1)
    contact = {(1, 0): 1}
    first = _solve(grid, contact, transient, west_k=300, east_k=320)
    assert contact == {(1, 0): 1}
    assert first == _solve(grid, {(0, 1): 1}, transient, west_k=300, east_k=320)
    contact[(1, 0)] = 2
    assert first != _solve(grid, contact, transient, west_k=300, east_k=320)
    assert first == _solve(grid, {(0, 1): 1}, transient, west_k=300, east_k=320)


@pytest.mark.parametrize("transient", [False, True])
@pytest.mark.parametrize(
    "grid,k,resistance,message",
    [
        (
            RectangularGrid((0, 1, 2), (0, 1), 1),
            1e-308,
            1e308,
            "face resistance factor",
        ),
        (RectangularGrid((0, 1, 2), (0, 1), 1e-100), 2, 1e308, "face conductance"),
        (
            RectangularGrid((0, 1e-100, 2e-100), (0, 1), 1),
            1e300,
            1,
            "face resistance factor",
        ),
    ],
)
def test_contact_arithmetic_range(grid, k, resistance, message, transient):
    with pytest.raises(ValueError, match=message):
        if transient:
            solve_transient_plate(
                grid,
                k,
                4,
                310,
                (0, 1),
                contact_resistance_m2_k_w={(0, 1): resistance},
            )
        else:
            solve_plate(grid, k, contact_resistance_m2_k_w={(0, 1): resistance})


@pytest.mark.parametrize("backend", ["dense", "sparse"])
@pytest.mark.parametrize("resistance", [0, 1e-12, 1, 1e6])
def test_small_and_large_resistance_limits(backend, resistance):
    result = solve_plate(
        RectangularGrid((0, 1, 2), (0, 1), 1),
        2,
        west_k=400,
        east_k=300,
        contact_resistance_m2_k_w={(0, 1): resistance},
        backend=backend,
    )
    q = 100 / (1 + resistance)
    assert result.temperatures_k == pytest.approx(
        (400 - q / 4, 300 + q / 4), abs=2e-10, rel=0
    )
    assert result.face_powers_w[0][1] == pytest.approx(q, abs=5e-9, rel=0)
    assert result.face_powers_w[1][0] == -result.face_powers_w[0][1]


def test_contact_does_not_create_an_anchor_or_allow_nonpositive_states():
    grid = RectangularGrid((0, 1, 2), (0, 1), 1)
    contacts = {(0, 1): 1}
    with pytest.raises(ValueError, match="nonunique"):
        solve_plate(grid, 2, contact_resistance_m2_k_w=contacts)
    with pytest.raises(ValueError):
        solve_transient_plate(
            grid,
            2,
            1,
            1,
            (0, 1),
            contact_resistance_m2_k_w=contacts,
            edge_flux_w_m2={"west": 10, "east": 10},
        )


def test_sparse_factors_remain_local_and_follow_exact_step_changes(monkeypatch):
    original = transient_networks.splu
    matrices = []

    def record(matrix):
        matrices.append(matrix.copy())
        return original(matrix)

    monkeypatch.setattr(transient_networks, "splu", record)
    results = []
    for resistance in (1, 2):
        results.append(
            solve_transient_plate(
                RectangularGrid((0, 1, 2), (0, 1), 1),
                2,
                4,
                (320, 300),
                (0, 0.25, 0.5, 1, 1.25),
                contact_resistance_m2_k_w={(0, 1): resistance},
                backend="sparse",
            )
        )
    assert len(matrices) == 6
    assert all(matrix.shape == (2, 2) and matrix.nnz == 4 for matrix in matrices)
    assert matrices[0][0, 1] != matrices[3][0, 1]
    assert results[0] != results[1]
