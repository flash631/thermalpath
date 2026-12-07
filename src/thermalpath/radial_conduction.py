"""Steady radial shell heat flow with positive tabulated conductivity."""

import math

from thermalpath.models import _scalar
from thermalpath.temperature_conductivity import TabulatedConductivity


def _radii(inner_radius_m: float, outer_radius_m: float) -> tuple[float, float]:
    inner = _scalar(inner_radius_m, "inner_radius_m", positive=True)
    outer = _scalar(outer_radius_m, "outer_radius_m", positive=True)
    if outer <= inner:
        raise ValueError("outer_radius_m must exceed inner_radius_m")
    return inner, outer


def _scaled_power(integral: float, factors: tuple[float, ...], divisor: float) -> float:
    """Scale a nonzero signed integral without large intermediate products."""
    mantissa, exponent = math.frexp(abs(integral))
    for factor in factors:
        part, power = math.frexp(factor)
        mantissa *= part
        exponent += power
    part, power = math.frexp(divisor)
    try:
        magnitude = math.ldexp(mantissa / part, exponent - power)
    except OverflowError as exc:
        raise ValueError("Radial power exceeds finite float range") from exc
    magnitude = _scalar(magnitude, "radial power magnitude", positive=True)
    return math.copysign(magnitude, integral)


def cylinder_conduction_power(
    inner_temperature_k: float,
    outer_temperature_k: float,
    *,
    inner_radius_m: float,
    outer_radius_m: float,
    length_m: float,
    conductivity: TabulatedConductivity,
) -> float:
    """Return steady total radial power through a cylindrical shell.

    Parameters
    ----------
    inner_temperature_k, outer_temperature_k : float
        Prescribed uniform surface temperatures within the table [K].
    inner_radius_m, outer_radius_m : float
        Finite positive radii, with outer strictly greater than inner [m].
    length_m : float
        Finite positive axial length [m].
    conductivity : TabulatedConductivity
        Positive piecewise-linear conductivity as a function of temperature.

    Returns
    -------
    float
        Total heat flow [W], positive from the inner to the outer surface.

    Raises
    ------
    ValueError
        Inputs violate their domains, table integration is out of range,
        or nonzero power overflows or rounds to zero.

    Notes
    -----
    Assumes a homogeneous isotropic shell, steady purely radial conduction,
    no internal generation, and no end losses, storage or contact resistance.
    Fourier's law gives ``Q = 2*pi*L*integral(To,Ti) k(T)dT / log(ro/ri)``.
    Positive conductivity gives a unique monotone temperature profile, which
    is not returned. All inputs are validated even at equal temperatures.
    Thin shells use log1p to retain the small radial separation. Exponent
    scaling avoids intermediate product overflow; the table's conservative
    integration limits still apply. Subnormal relative accuracy is not assured.
    """
    inner, outer = _radii(inner_radius_m, outer_radius_m)
    length = _scalar(length_m, "length_m", positive=True)
    if not isinstance(conductivity, TabulatedConductivity):
        raise ValueError("conductivity must be TabulatedConductivity")
    integral = conductivity.integral(outer_temperature_k, inner_temperature_k)
    if integral == 0:
        return 0.0
    relative_gap = (outer - inner) / inner
    logarithm = (
        math.log1p(relative_gap)
        if math.isfinite(relative_gap)
        else math.log(outer) - math.log(inner)
    )
    return _scaled_power(integral, (2 * math.pi, length), logarithm)


def sphere_conduction_power(
    inner_temperature_k: float,
    outer_temperature_k: float,
    *,
    inner_radius_m: float,
    outer_radius_m: float,
    conductivity: TabulatedConductivity,
) -> float:
    """Return steady total radial power through a spherical shell.

    Parameters
    ----------
    inner_temperature_k, outer_temperature_k : float
        Prescribed uniform surface temperatures within the table [K].
    inner_radius_m, outer_radius_m : float
        Finite positive radii, with outer strictly greater than inner [m].
    conductivity : TabulatedConductivity
        Positive piecewise-linear conductivity as a function of temperature.

    Returns
    -------
    float
        Total heat flow [W], positive from the inner to the outer surface.

    Raises
    ------
    ValueError
        Inputs violate their domains, table integration is out of range,
        or nonzero power overflows or rounds to zero.

    Notes
    -----
    Assumes a homogeneous isotropic shell, steady purely radial conduction,
    no internal generation, storage or contact resistance. Fourier's law gives
    ``Q = 4*pi*ri*ro*integral(To,Ti) k(T)dT / (ro-ri)``. Positive conductivity
    gives a unique monotone profile between the prescribed temperatures, which
    is not returned. All inputs are validated even at equal temperatures.
    Exponent scaling avoids intermediate product overflow/underflow; the
    table's conservative integration limits still apply. Subnormal relative
    accuracy is not assured. A solid sphere with zero inner radius is excluded.
    """
    inner, outer = _radii(inner_radius_m, outer_radius_m)
    if not isinstance(conductivity, TabulatedConductivity):
        raise ValueError("conductivity must be TabulatedConductivity")
    integral = conductivity.integral(outer_temperature_k, inner_temperature_k)
    if integral == 0:
        return 0.0
    return _scaled_power(integral, (4 * math.pi, inner, outer), outer - inner)
