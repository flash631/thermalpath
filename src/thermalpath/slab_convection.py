"""Steady slab conduction with tabulated properties and two surface films."""

from dataclasses import dataclass
from numbers import Integral

from thermalpath.boundaries import Convection
from thermalpath.models import _scalar
from thermalpath.temperature_conductivity import (
    TabulatedConductivity,
    slab_conduction_power,
)


@dataclass(frozen=True)
class SlabConvectionResult:
    """Store surface temperatures, signed heat flow and numerical diagnostics.

    Attributes
    ----------
    temperature1_k, temperature2_k : float
        Surface temperatures on sides 1 and 2 [K].
    heat_flux_w_m2, power_w : float
        Heat flux [W/m2] and power [W], positive from side 1 to side 2.
    conduction_residual_w_m2 : float
        Conductive flux evaluated at the returned surfaces minus the returned
        heat flux [W/m2]. This is a numerical mismatch, not physical validation.
    bracket_w_m2 : tuple of float
        Ordered numerical heat-flux bracket [W/m2]. Floating-point residual
        signs do not establish a rigorous interval enclosure.
    iterations : int
        Bisection updates; zero for an exact limit or a narrow initial bracket.
    """

    temperature1_k: float
    temperature2_k: float
    heat_flux_w_m2: float
    power_w: float
    conduction_residual_w_m2: float
    bracket_w_m2: tuple[float, float]
    iterations: int


def solve_slab_convection(
    convection1: Convection,
    convection2: Convection,
    *,
    thickness_m: float,
    area_m2: float,
    conductivity: TabulatedConductivity,
    flux_tolerance_w_m2: float = 1e-9,
    temperature_tolerance_k: float = 1e-10,
    max_iterations: int = 200,
) -> SlabConvectionResult:
    """Solve steady heat flow through a slab with a film on each face.

    Parameters
    ----------
    convection1, convection2 : Convection
        Constant nonnegative film coefficients and positive reservoir
        temperatures. Both reservoirs must be inside the conductivity table,
        including when a zero coefficient disables a film.
    thickness_m, area_m2 : float
        Finite positive slab thickness [m] and common face area [m2].
    conductivity : TabulatedConductivity
        Positive piecewise-linear conductivity [W/(m K)] versus temperature.
    flux_tolerance_w_m2 : float, optional
        Positive stopping width of the flux bracket [W/m2], default 1e-9.
    temperature_tolerance_k : float, optional
        Positive stopping width for each implied surface-temperature bracket
        [K], default 1e-10. Both width criteria must hold unless the computed
        residual is zero. Neither tolerance certifies physical accuracy.
    max_iterations : int, optional
        Positive maximum number of bisection updates, default 200.

    Returns
    -------
    SlabConvectionResult
        Surface temperatures, signed flux and power, and numerical diagnostics.

    Raises
    ------
    ValueError
        Inputs are invalid, both films are disabled (nonunique temperature),
        required arithmetic is nonfinite or lost to zero, or bisection fails.

    Notes
    -----
    The slab is homogeneous and isotropic, with constant area and no internal
    generation, side loss, contact resistance, radiation or storage. With
    positive films, ``T1=Ta1-q/h1``, ``T2=Ta2+q/h2`` and
    ``integral(T2,T1) k(T) dT = q*L``. Positivity of k and the films makes the
    scalar equation strictly monotone and its root unique. A single disabled
    film gives zero flow and uniform temperature at the other reservoir.

    The solve uses hot-to-cold flux magnitude and maps back to the input order.
    Surface subtraction and integral roundoff can limit accuracy. The returned
    residual covers conduction only; film mismatches can be evaluated from
    the returned temperatures. Conservative range checks may reject a finite
    exact solution. There is no uniform relative accuracy near zero flow.
    Use solve_slab_temperature with the returned surfaces for interior values.
    """
    length = _scalar(thickness_m, "thickness_m", positive=True)
    area = _scalar(area_m2, "area_m2", positive=True)
    flux_tol = _scalar(flux_tolerance_w_m2, "flux_tolerance_w_m2", positive=True)
    temp_tol = _scalar(
        temperature_tolerance_k, "temperature_tolerance_k", positive=True
    )
    if (
        isinstance(max_iterations, bool)
        or not isinstance(max_iterations, Integral)
        or max_iterations <= 0
    ):
        raise ValueError("max_iterations must be a positive integer")
    if not isinstance(conductivity, TabulatedConductivity):
        raise ValueError("conductivity must be TabulatedConductivity")
    if not all(isinstance(film, Convection) for film in (convection1, convection2)):
        raise ValueError("Both boundaries must be Convection")
    first = conductivity._temperature(convection1.ambient_temperature_k)
    second = conductivity._temperature(convection2.ambient_temperature_k)
    h1, h2 = convection1.coefficient_w_m2_k, convection2.coefficient_w_m2_k
    if h1 == h2 == 0:
        raise ValueError("Two insulated faces do not determine a unique temperature")
    if h1 == 0 or h2 == 0 or first == second:
        temperature = second if h1 == 0 else first
        return SlabConvectionResult(temperature, temperature, 0.0, 0.0, 0.0, (0, 0), 0)

    forward = first > second
    hot, cold = (first, second) if forward else (second, first)
    hhot, hcold = (h1, h2) if forward else (h2, h1)
    hsmall, hlarge = sorted((h1, h2))
    ratio = _scalar(hsmall / hlarge, "film coefficient ratio", positive=True)
    upper = _scalar(
        (hot - cold) * (hsmall / (1 + ratio)), "maximum flux", positive=True
    )
    lower = 0.0

    def evaluate(flux: float) -> tuple[float, float, float]:
        hot_drop = _scalar(flux / hhot, "hot film drop", positive=flux > 0)
        cold_rise = _scalar(flux / hcold, "cold film rise", positive=flux > 0)
        thot, tcold = hot - hot_drop, cold + cold_rise
        conducted = slab_conduction_power(
            thot, tcold, thickness_m=length, area_m2=1.0, conductivity=conductivity
        )
        residual = _scalar(conducted - flux, "conduction residual")
        return thot, tcold, residual

    def result(flux: float, iterations: int) -> SlabConvectionResult:
        thot, tcold, residual = evaluate(flux)
        power = _scalar(flux * area, "power magnitude", positive=True)
        sign = 1.0 if forward else -1.0
        bracket = (lower, upper) if forward else (-upper, -lower)
        return SlabConvectionResult(
            thot if forward else tcold,
            tcold if forward else thot,
            sign * flux,
            sign * power,
            sign * residual,
            bracket,
            iterations,
        )

    def narrow() -> bool:
        width = upper - lower
        return width <= flux_tol and width / hsmall <= temp_tol

    if evaluate(lower)[2] <= 0 or evaluate(upper)[2] >= 0:
        raise ValueError("Could not resolve a signed slab convection bracket")
    if narrow():
        return result(lower + (upper - lower) / 2, 0)
    for iteration in range(1, max_iterations + 1):
        middle = lower + (upper - lower) / 2
        if middle == lower or middle == upper:
            raise ValueError("Slab convection stagnated above tolerance")
        residual = evaluate(middle)[2]
        if residual == 0:
            lower = upper = middle
            return result(middle, iteration)
        if residual > 0:
            lower = middle
        else:
            upper = middle
        if narrow():
            return result(lower + (upper - lower) / 2, iteration)
    raise ValueError("Slab convection exceeded max_iterations")
