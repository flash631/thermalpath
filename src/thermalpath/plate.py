"""Finite-volume plates with cellwise conductivity and prescribed heaters."""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from thermalpath.boundaries import Convection
from thermalpath.grid import RectangularGrid, _index
from thermalpath.models import Link, Network, Node, _scalar
from thermalpath.networks import solve_steady
from thermalpath.plate_diagnostics import PlateBalance, _plate_balance
from thermalpath.plate_materials import OrthotropicConductivity
from thermalpath.sources import RectangularHeater, map_heaters


@dataclass(frozen=True)
class PlateResult:
    """Store cell temperatures and outward lateral and broad-face powers.

    Attributes
    ----------
    temperatures_k : tuple of float
        Cell temperatures [K], in the grid's x-first flat order.
    face_powers_w : tuple of tuple of float
        Outward heat flow [W] for each cell, in west/east/south/north order.
        Positive means heat leaves that cell. Shared faces have opposite signs;
        insulated outer faces have exactly zero flow.
    broad_face_powers_w : tuple of float
        Combined outward power [W] through both broad faces, one value per
        cell. Solver results contain zeros when broad faces are insulated.
    balance : PlateBalance or None
        Physical balances and separate assembled-system residuals. Always
        populated by solve_plate; None for older manually constructed results.
    """

    temperatures_k: tuple[float, ...]
    face_powers_w: tuple[tuple[float, ...], ...]
    broad_face_powers_w: tuple[float, ...] = ()
    balance: PlateBalance | None = None


def solve_plate(
    grid: RectangularGrid,
    conductivity_w_m_k: float | Sequence[float] | OrthotropicConductivity,
    *,
    west_k: float | None = None,
    east_k: float | None = None,
    south_k: float | None = None,
    north_k: float | None = None,
    edge_flux_w_m2: Mapping[str, float] | None = None,
    edge_convection: Mapping[str, Convection] | None = None,
    face_convection: Convection | None = None,
    heaters: Sequence[RectangularHeater] = (),
    contact_resistance_m2_k_w: Mapping[tuple[int, int], float] | None = None,
    backend: Literal["dense", "sparse"] = "dense",
) -> PlateResult:
    """Solve a steady plate with prescribed or convective boundaries.

    Parameters
    ----------
    grid : RectangularGrid
        Orthogonal cells with constant positive thickness [m].
    conductivity_w_m_k : float, sequence of float or OrthotropicConductivity
        Finite positive isotropic conductivity [W/(m K)]. A scalar applies
        everywhere; a flat sequence supplies one value per cell in x-first
        order. Material interfaces must follow cell faces.
        OrthotropicConductivity supplies separate positive x/y components
        aligned with the grid; off-diagonal conductivity is not supported.
    west_k, east_k, south_k, north_k : float or None, optional
        Constant positive temperature [K] on the named geometric edge.
        None leaves the edge available for flux or convection; if neither is
        supplied, it is insulated. Adjacent edges may differ.
    edge_flux_w_m2 : mapping of str to float or None, optional
        Constant outward-positive flux [W/m2] on any of west/east/south/north.
        Negative values heat the plate. Uses lateral area including thickness.
    edge_convection : mapping of str to Convection or None, optional
        Constant film data on named lateral edges. Includes the adjacent
        half-cell conduction resistance. Each edge permits only one boundary
        type, including explicitly supplied zero flux or zero coefficient.
    face_convection : Convection or None, optional
        Combined broad-face coefficient times projected cell area. The
        coefficient is the sum for both faces, with a shared ambient and no
        extra factor of two. Temperature is uniform through the thickness.
    heaters : sequence of RectangularHeater, optional
        Uniform nonnegative heat inputs integrated over cell/footprint overlaps.
        Every footprint must lie fully inside the plate; overlapping inputs add.
    contact_resistance_m2_k_w : mapping of tuple of int to float or None, optional
        Finite nonnegative area-specific contact resistance [m2 K/W] on internal
        faces. Keys are pairs of adjacent flat cell indices in either order;
        duplicate reversed pairs are rejected. Omitted pairs and zero values
        mean perfect contact. Interfaces have no heat storage. The mapping is
        copied; exterior and broad-face contacts are not supported.
    backend : {"dense", "sparse"}, optional
        Dense NumPy solve by default. Select sparse explicitly for SciPy's
        sparse assembly and SuperLU solve through the steady-network solver.

    Returns
    -------
    PlateResult
        Cell temperatures, lateral/broad powers and separate physical/linear
        balance diagnostics. No automatic residual acceptance threshold.

    Raises
    ------
    ValueError
        Inputs are invalid, no fixed or positive-convection anchor exists,
        a conductance is outside positive finite float range, the backend
        is invalid, or the underlying steady solve fails.

    Notes
    -----
    Solves sum_lateral Q_out + Q_broad_out = mapped_heater_power. Conductance is
    A / (d_cell/k_cell + R_contact + d_other/k_other), using the two half widths
    and the optional area-specific contact resistance.
    For orthotropic material, k is the component normal to that face.
    A includes thickness. A fixed boundary uses G = k_cell*A/d_cell,
    with the cell half width, not the full width. Edge convection uses
    G = A/(d_cell/k_cell + 1/h). Broad-face exchange uses G = h_sum*dx*dy,
    without a through-thickness resistance. Heater watts have no extra
    thickness factor. There is no storage. See docs/sources.md and
    docs/plate_boundaries.md for conventions and limits.
    Reuses the steady-network solver. Dense matrix storage grows quadratically
    with cell count; sparse matrix storage follows the populated entries.
    Sparse factorization can require additional storage. Finite results do not
    certify accuracy, mesh convergence or physical validity. See docs/plate.md.
    """
    assembly = _assemble_plate(
        grid,
        conductivity_w_m_k,
        west_k=west_k,
        east_k=east_k,
        south_k=south_k,
        north_k=north_k,
        edge_flux_w_m2=edge_flux_w_m2,
        edge_convection=edge_convection,
        face_convection=face_convection,
        heaters=heaters,
        contact_resistance_m2_k_w=contact_resistance_m2_k_w,
    )
    heater_powers = assembly.heater_powers
    powers = [list(row) for row in assembly.prescribed_powers]
    faces = assembly.faces
    broad_links = assembly.broad_links
    if not assembly.anchored:
        try:
            net_input = math.fsum(
                [*heater_powers, *(-q for cell_powers in powers for q in cell_powers)]
            )
        except OverflowError as exc:
            raise ValueError(
                "net prescribed plate power is outside float range"
            ) from exc
        if net_input != 0:
            raise ValueError(
                f"unanchored plate has incompatible net input {net_input!r} W; "
                "no steady solution exists without a temperature anchor "
                "or balanced load"
            )
        raise ValueError(
            "at least one fixed-temperature or positive-convection anchor is required; "
            "balanced unanchored plate has nonunique absolute temperature"
        )
    result = solve_steady(assembly.network, backend=backend)
    for link_id, cell, side, neighbor in faces:
        power = result.link_powers_w[link_id]
        powers[cell][side] = power
        if neighbor is not None:
            powers[neighbor][side - 1] = -power
    broad_powers = [0.0] * grid.cell_count
    for link_id, cell in broad_links:
        broad_powers[cell] = result.link_powers_w[link_id]
    return PlateResult(
        tuple(result.temperatures_k[str(cell)] for cell in range(grid.cell_count)),
        tuple(tuple(cell_powers) for cell_powers in powers),
        tuple(broad_powers),
        _plate_balance(
            grid,
            heater_powers,
            powers,
            broad_powers,
            tuple(
                result.linear_residual_w[str(cell)] for cell in range(grid.cell_count)
            ),
        ),
    )


@dataclass(frozen=True)
class _PlateAssembly:
    """Share the same constant plate laws between steady and transient solves."""

    network: Network
    heater_powers: tuple[float, ...]
    prescribed_powers: tuple[tuple[float, ...], ...]
    faces: tuple[tuple[str, int, int, int | None], ...]
    broad_links: tuple[tuple[str, int], ...]
    anchored: bool


def _assemble_plate(
    grid: RectangularGrid,
    conductivity_w_m_k: float | Sequence[float] | OrthotropicConductivity,
    *,
    west_k: float | None,
    east_k: float | None,
    south_k: float | None,
    north_k: float | None,
    edge_flux_w_m2: Mapping[str, float] | None,
    edge_convection: Mapping[str, Convection] | None,
    face_convection: Convection | None,
    heaters: Sequence[RectangularHeater],
    contact_resistance_m2_k_w: Mapping[tuple[int, int], float] | None = None,
) -> _PlateAssembly:
    """Assemble constant conductances and loads, allowing unanchored plates."""
    if not isinstance(grid, RectangularGrid):
        raise ValueError("grid must be a RectangularGrid")
    contacts = _contact_resistances(grid, contact_resistance_m2_k_w)
    heater_powers = map_heaters(grid, heaters)
    if isinstance(conductivity_w_m_k, OrthotropicConductivity):
        kx = _conductivities(conductivity_w_m_k.kx_w_m_k, grid.cell_count)
        ky = _conductivities(conductivity_w_m_k.ky_w_m_k, grid.cell_count)
    else:
        kx = ky = _conductivities(conductivity_w_m_k, grid.cell_count)
    edges = (west_k, east_k, south_k, north_k)
    names = ("west", "east", "south", "north")
    fluxes = _edge_mapping(edge_flux_w_m2, "edge_flux_w_m2", names)
    convection = _edge_mapping(edge_convection, "edge_convection", names)
    fluxes = {name: _scalar(value, "edge flux") for name, value in fluxes.items()}
    for boundary in (*convection.values(), face_convection):
        if boundary is not None and not isinstance(boundary, Convection):
            raise ValueError("convection data must be Convection")
    if any(value is None for value in convection.values()):
        raise ValueError("edge_convection entries must be Convection")
    nodes = []
    for name, temperature in zip(names, edges, strict=True):
        if sum((temperature is not None, name in fluxes, name in convection)) > 1:
            raise ValueError(f"{name} has more than one boundary type")
        if temperature is not None:
            nodes.append(Node(name, fixed_temperature_k=temperature))
        elif name in convection and convection[name].coefficient_w_m2_k > 0:
            nodes.append(
                Node(name, fixed_temperature_k=convection[name].ambient_temperature_k)
            )
    if face_convection is not None and face_convection.coefficient_w_m2_k > 0:
        nodes.append(
            Node("broad", fixed_temperature_k=face_convection.ambient_temperature_k)
        )
    anchored = bool(nodes)

    widths = tuple(
        b - a for a, b in zip(grid.x_edges_m[:-1], grid.x_edges_m[1:], strict=True)
    )
    heights = tuple(
        b - a for a, b in zip(grid.y_edges_m[:-1], grid.y_edges_m[1:], strict=True)
    )
    links = []
    faces = []
    broad_links = []
    powers = [[0.0] * 4 for _ in range(grid.cell_count)]
    for cell in range(grid.cell_count):
        ix, iy = grid.indices(cell)
        distances = (widths[ix] / 2,) * 2 + (heights[iy] / 2,) * 2
        for side, neighbor in enumerate(grid.neighbors(cell)):
            conductivities = kx if side < 2 else ky
            conductivity = conductivities[cell]
            if neighbor is not None:
                if side in (0, 2):
                    continue  # Each internal face is constructed once.
                jx, jy = grid.indices(neighbor)
                other_half = widths[jx] / 2 if side == 1 else heights[jy] / 2
                distance = distances[side] + other_half
                endpoint = str(neighbor)
            else:
                name = names[side]
                if name in fluxes:
                    power = _scalar(
                        fluxes[name] * grid.face_areas_m2(cell)[side], "flux power"
                    )
                    if power == 0 and fluxes[name] != 0:
                        raise ValueError(
                            "flux power has nonzero magnitude below the float range"
                        )
                    powers[cell][side] = power
                    continue
                if edges[side] is None:
                    if (
                        name not in convection
                        or convection[name].coefficient_w_m2_k == 0
                    ):
                        continue
                distance = distances[side]
                endpoint = names[side]
            distance = _scalar(distance, "face distance", positive=True)
            area = grid.face_areas_m2(cell)[side]
            contact = 0.0 if neighbor is None else contacts.get((cell, neighbor), 0.0)
            if neighbor is None and names[side] in convection:
                film = convection[names[side]].coefficient_w_m2_k
                half_resistance = _scalar(
                    distance / conductivity, "edge resistance factor", positive=True
                )
                film_resistance = _scalar(
                    1 / film, "film resistance factor", positive=True
                )
                resistance_factor = _scalar(
                    half_resistance + film_resistance,
                    "edge resistance factor",
                    positive=True,
                )
                conductance = area / resistance_factor
            elif neighbor is not None and (
                conductivity != conductivities[neighbor] or contact > 0
            ):
                # Half-cell and contact resistance factors share the same area.
                left = _scalar(
                    distances[side] / conductivity,
                    "face resistance factor",
                    positive=True,
                )
                right = _scalar(
                    other_half / conductivities[neighbor],
                    "face resistance factor",
                    positive=True,
                )
                resistance_factor = _scalar(
                    left + right + contact, "face resistance factor", positive=True
                )
                conductance = area / resistance_factor
            else:
                conductance = conductivity * area / distance
            conductance = _scalar(conductance, "face conductance", positive=True)
            link_id = str(len(links))
            links.append(Link(link_id, str(cell), endpoint, conductance))
            faces.append((link_id, cell, side, neighbor))

        try:
            load = math.fsum([heater_powers[cell], *(-power for power in powers[cell])])
        except OverflowError as exc:
            raise ValueError("summed flux and heater power must be finite") from exc
        nodes.append(Node(str(cell), power_w=load))
        if face_convection is not None and face_convection.coefficient_w_m2_k > 0:
            conductance = _scalar(
                face_convection.coefficient_w_m2_k * grid.cell_area_m2(cell),
                "broad-face conductance",
                positive=True,
            )
            link_id = str(len(links))
            links.append(Link(link_id, str(cell), "broad", conductance))
            broad_links.append((link_id, cell))

    return _PlateAssembly(
        Network(tuple(nodes), tuple(links)),
        heater_powers,
        tuple(tuple(row) for row in powers),
        tuple(faces),
        tuple(broad_links),
        anchored,
    )


def _contact_resistances(
    grid: RectangularGrid, value: Mapping[tuple[int, int], float] | None
) -> dict[tuple[int, int], float]:
    """Copy finite internal-face resistance data in increasing cell order."""
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise ValueError("contact resistance must map cell-index pairs to values")
    result = {}
    for pair, resistance in value.items():
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise ValueError("contact resistance keys must be pairs of cell indices")
        a, b = (_index(cell, grid.cell_count, "contact cell") for cell in pair)
        if b not in grid.neighbors(a):
            raise ValueError("contact cells must share an internal face")
        key = (min(a, b), max(a, b))
        if key in result:
            raise ValueError("contact face must not be supplied in both orientations")
        normalized = _scalar(resistance, "contact resistance")
        if normalized < 0:
            raise ValueError("contact resistance must be nonnegative")
        result[key] = normalized
    return result


def _conductivities(value: float | Sequence[float], count: int) -> tuple[float, ...]:
    """Preserve the scalar/cellwise conductivity domain for each direction."""
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        if len(value) != count:
            raise ValueError("conductivity sequence must contain one value per cell")
        return tuple(
            _scalar(item, f"conductivity_w_m_k[{cell}]", positive=True)
            for cell, item in enumerate(value)
        )
    return (_scalar(value, "conductivity_w_m_k", positive=True),) * count


def _edge_mapping[T](
    value: Mapping[str, T] | None, label: str, names: tuple[str, ...]
) -> dict[str, T]:
    """Copy a mapping and reject misspelled edge names."""
    if value is None:
        return {}
    if not isinstance(value, Mapping) or any(name not in names for name in value):
        raise ValueError(f"{label} must map west/east/south/north names to values")
    return dict(value)
