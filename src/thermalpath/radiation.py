"""Gray-surface radiation and a uniform steady surface balance in SI units."""

import math
from dataclasses import dataclass
from numbers import Integral

from thermalpath.boundaries import Convection
from thermalpath.models import _scalar

# Rounded decimal approximation to the SI-derived Stefan-Boltzmann constant.
STEFAN_BOLTZMANN_W_M2_K4 = 5.670374419e-8


def _emissivity(value: float) -> float:
    """Normalize a constant gray emissivity in the closed unit interval."""
    value = _scalar(value, "emissivity")
    if not 0 <= value <= 1:
        raise ValueError("emissivity must be between zero and one")
    return value


def _product(a: float, b: float, name: str) -> float:
    """Reject a nonfinite product or complete loss of nonzero magnitude."""
    value = _scalar(a * b, name)
    if value == 0 and a != 0 and b != 0:
        raise ValueError(f"{name} has nonzero magnitude below the float range")
    return value


def radiation_heat_flux(
    temperature_k: float, surroundings_temperature_k: float, emissivity: float
) -> float:
    """Return net outward radiation flux to large black surroundings.

    Parameters
    ----------
    temperature_k, surroundings_temperature_k : float
        Finite positive surface and isothermal surroundings temperatures [K].
    emissivity : float
        Constant diffuse-gray surface emissivity in [0, 1]. Zero disables
        radiation, but both temperatures must still be valid.

    Returns
    -------
    float
        Net flux [W/m2], positive from the surface to the surroundings.

    Raises
    ------
    ValueError
        An input violates its domain, an intermediate is nonfinite, or a
        nonzero product is lost below floating-point range.

    Notes
    -----
    The opaque surface sees a large black isothermal enclosure with view
    factor one through a nonparticipating medium of refractive index one.
    The law is
    ``emissivity * sigma * (T**4 - T_surroundings**4)``. The implementation
    factors the fourth-power difference to reduce cancellation near equality.
    Sigma is the rounded value 5.670374419e-8 W/(m2 K4). This is not a
    general enclosure, spectral, or participating-medium radiation model.
    Conservative intermediate range checks can reject a finite exact result.
    """
    temperature = _scalar(temperature_k, "temperature_k", positive=True)
    surroundings = _scalar(
        surroundings_temperature_k, "surroundings_temperature_k", positive=True
    )
    emissivity = _emissivity(emissivity)
    if emissivity == 0 or temperature == surroundings:
        return 0.0
    coefficient = _product(
        emissivity, STEFAN_BOLTZMANN_W_M2_K4, "radiation coefficient"
    )
    coefficient = _product(
        coefficient, temperature + surroundings, "radiation coefficient"
    )
    coefficient = _product(
        coefficient,
        _scalar(
            temperature * temperature + surroundings * surroundings,
            "squared temperature sum",
            positive=True,
        ),
        "radiation coefficient",
    )
    return _product(coefficient, temperature - surroundings, "radiation heat flux")


@dataclass(frozen=True)
class SurfaceEquilibriumResult:
    """Store a computed surface temperature and separate flux diagnostics.

    Attributes
    ----------
    temperature_k : float
        Computed uniform surface temperature [K].
    radiation_heat_flux_w_m2, convection_heat_flux_w_m2 : float
        Component fluxes [W/m2], positive outward, on the same reference area.
    balance_residual_w_m2 : float
        Radiation plus convection minus prescribed inward flux [W/m2].
    bracket_k : tuple of float
        Final numerical bracket [K]. A computed zero residual gives a point
        bracket. Floating-point signs are not certified interval bounds.
    iterations : int
        Number of bisection updates; zero for an initial endpoint or an
        initially sufficiently narrow bracket.
    """

    temperature_k: float
    radiation_heat_flux_w_m2: float
    convection_heat_flux_w_m2: float
    balance_residual_w_m2: float
    bracket_k: tuple[float, float]
    iterations: int


def solve_surface_equilibrium(
    heat_flux_w_m2: float,
    emissivity: float,
    surroundings_temperature_k: float,
    temperature_bounds_k: tuple[float, float],
    *,
    convection: Convection | None = None,
    temperature_tolerance_k: float = 1e-10,
    max_iterations: int = 200,
) -> SurfaceEquilibriumResult:
    """Solve a uniform steady surface balance by bracketed bisection.

    Parameters
    ----------
    heat_flux_w_m2 : float
        Finite prescribed heat input per surface area [W/m2], positive inward;
        negative values describe extraction.
    emissivity : float
        Constant diffuse-gray emissivity in [0, 1].
    surroundings_temperature_k : float
        Finite positive radiation reservoir temperature [K].
    temperature_bounds_k : tuple of float
        Two finite positive increasing temperatures [K] bracketing the root.
        Lists are also accepted and are not modified.
    convection : Convection or None, optional
        Constant film coefficient and air temperature. Its coefficient refers
        to the same surface area as the input and radiation flux; no second
        face is added. None disables convection.
    temperature_tolerance_k : float, optional
        Finite positive absolute stopping width of the numerical bracket [K].
        Default 1e-10 K. This is not a physical temperature-error certificate.
    max_iterations : int, optional
        Positive maximum number of bisection updates, default 200.

    Returns
    -------
    SurfaceEquilibriumResult
        Temperature, component fluxes, balance residual and iteration details.

    Raises
    ------
    ValueError
        An input is invalid, both exchange coefficients vanish, the bounds
        do not bracket a root, arithmetic is out of range, or iteration fails
        to reach the requested width before stagnation or the iteration limit.

    Notes
    -----
    Solve ``e*sigma*(T**4-Tr**4) + h*(T-Ta) - q_in = 0``. With e or h
    positive, its derivative is positive for T > 0, so a bracketed positive
    root is unique in exact arithmetic. A computed zero residual also stops
    iteration. Bracket width and residual describe the numerical calculation;
    they do not bound modeling error or certify floating-point signs.
    Radiation assumptions match :func:`radiation_heat_flux`. No spatial,
    transient, conduction, or temperature-dependent property model is added.
    """
    source = _scalar(heat_flux_w_m2, "heat_flux_w_m2")
    emissivity = _emissivity(emissivity)
    surroundings = _scalar(
        surroundings_temperature_k, "surroundings_temperature_k", positive=True
    )
    tolerance = _scalar(
        temperature_tolerance_k, "temperature_tolerance_k", positive=True
    )
    if (
        isinstance(max_iterations, bool)
        or not isinstance(max_iterations, Integral)
        or max_iterations <= 0
    ):
        raise ValueError("max_iterations must be a positive integer")
    if convection is not None and not isinstance(convection, Convection):
        raise ValueError("convection must be Convection or None")
    coefficient = 0.0 if convection is None else convection.coefficient_w_m2_k
    ambient = surroundings if convection is None else convection.ambient_temperature_k
    if emissivity == 0 and coefficient == 0:
        raise ValueError("A positive emissivity or convection coefficient is required")
    if (
        not isinstance(temperature_bounds_k, (tuple, list))
        or len(temperature_bounds_k) != 2
    ):
        raise ValueError("temperature_bounds_k must contain two temperatures")
    lower, upper = (
        _scalar(value, "temperature_bounds_k", positive=True)
        for value in temperature_bounds_k
    )
    if lower >= upper:
        raise ValueError("temperature_bounds_k must be strictly increasing")

    def evaluate(temperature: float) -> tuple[float, float, float]:
        radiative = radiation_heat_flux(temperature, surroundings, emissivity)
        convective = _product(
            coefficient, temperature - ambient, "convection heat flux"
        )
        try:
            residual = math.fsum((radiative, convective, -source))
        except OverflowError as exc:
            raise ValueError("Surface balance residual exceeds float range") from exc
        return radiative, convective, _scalar(residual, "surface balance residual")

    def result(temperature: float, iterations: int) -> SurfaceEquilibriumResult:
        return SurfaceEquilibriumResult(
            temperature, *evaluate(temperature), (lower, upper), iterations
        )

    low_residual = evaluate(lower)[2]
    high_residual = evaluate(upper)[2]
    if low_residual == 0:
        upper = lower
        return result(lower, 0)
    if high_residual == 0:
        lower = upper
        return result(upper, 0)
    if low_residual > 0 or high_residual < 0:
        raise ValueError("temperature_bounds_k do not bracket a positive equilibrium")
    if upper - lower <= tolerance:
        return result(lower + (upper - lower) / 2, 0)
    for iteration in range(1, max_iterations + 1):
        middle = lower + (upper - lower) / 2
        if middle == lower or middle == upper:
            raise ValueError(
                "Surface equilibrium stagnated above temperature tolerance"
            )
        residual = evaluate(middle)[2]
        if residual == 0:
            lower = upper = middle
            return result(middle, iteration)
        if residual < 0:
            lower = middle
        else:
            upper = middle
        if upper - lower <= tolerance:
            return result(lower + (upper - lower) / 2, iteration)
    raise ValueError("Surface equilibrium exceeded max_iterations")
