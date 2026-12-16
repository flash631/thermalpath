"""Steady radial temperatures from a positive conductivity table."""

import math
from dataclasses import dataclass

from thermalpath.models import _scalar
from thermalpath.radial_conduction import _radii
from thermalpath.slab_temperature import solve_slab_temperature
from thermalpath.temperature_conductivity import TabulatedConductivity


@dataclass(frozen=True)
class RadialTemperatureResult:
    """Store a shell temperature and scalar inversion diagnostics.

    Attributes
    ----------
    temperature_k : float
        Temperature at the requested radius [K].
    integral_residual_w_m : float
        Signed transformed-equation residual [W/m], increasing with
        temperature. This is not a power-balance residual.
    bracket_k : tuple of float
        Final numerical temperature bracket [K]. Floating-point residual
        signs do not certify an interval enclosure or physical accuracy.
    iterations : int
        Bisection updates; zero for exact boundary/equal-temperature returns
        or an initially sufficiently narrow temperature bracket.
    """

    temperature_k: float
    integral_residual_w_m: float
    bracket_k: tuple[float, float]
    iterations: int


def _log_ratio(lower: float, upper: float) -> float:
    gap = (upper - lower) / lower
    return math.log1p(gap) if math.isfinite(gap) else math.log(upper) - math.log(lower)


def _solve_radial_temperature(
    inner_temperature_k: float,
    outer_temperature_k: float,
    inner_radius_m: float,
    outer_radius_m: float,
    radius_m: float,
    conductivity: TabulatedConductivity,
    temperature_tolerance_k: float,
    max_iterations: int,
    *,
    cylindrical: bool,
) -> RadialTemperatureResult:
    inner, outer = _radii(inner_radius_m, outer_radius_m)
    radius = _scalar(radius_m, "radius_m", positive=True)
    if not inner <= radius <= outer:
        raise ValueError("radius_m must lie between inner_radius_m and outer_radius_m")
    if not isinstance(conductivity, TabulatedConductivity):
        raise ValueError("conductivity must be TabulatedConductivity")
    first = conductivity._temperature(inner_temperature_k)
    second = conductivity._temperature(outer_temperature_k)
    if radius == inner or radius == outer or first == second:
        fraction = float(radius == outer)
    else:
        if cylindrical:
            total = _log_ratio(inner, outer)
            from_inner = _log_ratio(inner, radius) / total
            from_outer = _log_ratio(radius, outer) / total
        else:
            from_inner = ((radius - inner) / radius) / ((outer - inner) / outer)
            from_outer = ((outer - radius) / (outer - inner)) * (inner / radius)
        # Compute the nearer resistance distance directly, never as 1 - fraction.
        fraction = _scalar(
            min(from_inner, from_outer), "radial resistance fraction", positive=True
        )
        if from_outer < from_inner:
            first, second = second, first

    result = solve_slab_temperature(
        first,
        second,
        position_m=fraction,
        thickness_m=1.0,
        conductivity=conductivity,
        temperature_tolerance_k=temperature_tolerance_k,
        max_iterations=max_iterations,
    )
    return RadialTemperatureResult(
        result.temperature_k,
        result.integral_residual_w_m,
        result.bracket_k,
        result.iterations,
    )


def solve_cylinder_temperature(
    inner_temperature_k: float,
    outer_temperature_k: float,
    *,
    inner_radius_m: float,
    outer_radius_m: float,
    radius_m: float,
    conductivity: TabulatedConductivity,
    temperature_tolerance_k: float = 1e-10,
    max_iterations: int = 200,
) -> RadialTemperatureResult:
    """Return one steady temperature inside a cylindrical shell.

    Parameters
    ----------
    inner_temperature_k, outer_temperature_k : float
        Prescribed uniform positive surface temperatures within the table [K].
    inner_radius_m, outer_radius_m : float
        Positive finite radii, with outer strictly greater than inner [m].
    radius_m : float
        Radius between the two surfaces inclusive [m].
    conductivity : TabulatedConductivity
        Positive piecewise-linear conductivity as a function of temperature.
    temperature_tolerance_k : float, optional
        Positive numerical bracket stopping width [K], default 1e-10.
    max_iterations : int, optional
        Positive maximum bisection updates, default 200.

    Returns
    -------
    RadialTemperatureResult
        Temperature, signed integral residual, numerical bracket and iterations.

    Raises
    ------
    ValueError
        An input is invalid, required arithmetic is nonfinite or lost to zero,
        or the iteration limit or floating-point stagnation prevents convergence.

    Notes
    -----
    Assumes homogeneous isotropic material, purely radial steady conduction,
    uniform surface temperatures and no generation, storage, contacts or end
    losses. For U'=k(T), ``U(T(r))=(1-s)*U(Ti)+s*U(To)`` where
    ``s=log(r/ri)/log(ro/ri)``. Positive k gives a unique monotone profile.
    Cylinder length cancels. Both boundary fractions are evaluated directly.
    The local conductivity integral is inverted by bisection from the nearer
    boundary in resistance coordinates. Its residual increases with temperature.
    Brackets and tolerances describe the numerical iteration, not material or
    physical uncertainty. Conservative table and floating-point range limits
    apply. Endpoints and equal-temperature cases return exactly after checks.
    """
    return _solve_radial_temperature(
        inner_temperature_k,
        outer_temperature_k,
        inner_radius_m,
        outer_radius_m,
        radius_m,
        conductivity,
        temperature_tolerance_k,
        max_iterations,
        cylindrical=True,
    )


def solve_sphere_temperature(
    inner_temperature_k: float,
    outer_temperature_k: float,
    *,
    inner_radius_m: float,
    outer_radius_m: float,
    radius_m: float,
    conductivity: TabulatedConductivity,
    temperature_tolerance_k: float = 1e-10,
    max_iterations: int = 200,
) -> RadialTemperatureResult:
    """Return one steady temperature inside a spherical shell.

    Parameters
    ----------
    inner_temperature_k, outer_temperature_k : float
        Prescribed uniform positive surface temperatures within the table [K].
    inner_radius_m, outer_radius_m : float
        Positive finite radii, with outer strictly greater than inner [m].
    radius_m : float
        Radius between the two surfaces inclusive [m].
    conductivity : TabulatedConductivity
        Positive piecewise-linear conductivity as a function of temperature.
    temperature_tolerance_k : float, optional
        Positive numerical bracket stopping width [K], default 1e-10.
    max_iterations : int, optional
        Positive maximum bisection updates, default 200.

    Returns
    -------
    RadialTemperatureResult
        Temperature, signed integral residual, numerical bracket and iterations.

    Raises
    ------
    ValueError
        An input is invalid, required arithmetic is nonfinite or lost to zero,
        or the iteration limit or floating-point stagnation prevents convergence.

    Notes
    -----
    Assumes homogeneous isotropic material, purely radial steady conduction,
    uniform surface temperatures and no generation, storage or contacts.
    A solid sphere with zero inner radius is excluded. For U'=k(T),
    ``U(T(r))=(1-s)*U(Ti)+s*U(To)`` with
    ``s=(1/ri-1/r)/(1/ri-1/ro)``. Positive k gives a unique monotone profile.
    Scaled radial differences evaluate both boundary fractions without
    subtracting reciprocals. The local integral is inverted by bisection from
    the nearer boundary in resistance coordinates; its residual increases with
    temperature. The numerical bracket is not a certified error bound.
    Conservative table and arithmetic range limits apply, including rejection
    when a positive boundary fraction rounds to zero. Endpoints and equal
    temperatures return exactly after validation. Subnormal accuracy is limited.
    """
    return _solve_radial_temperature(
        inner_temperature_k,
        outer_temperature_k,
        inner_radius_m,
        outer_radius_m,
        radius_m,
        conductivity,
        temperature_tolerance_k,
        max_iterations,
        cylindrical=False,
    )
