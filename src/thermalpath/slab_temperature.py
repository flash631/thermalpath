"""Steady slab temperatures from a positive conductivity table."""

from dataclasses import dataclass
from numbers import Integral

from thermalpath.models import _scalar
from thermalpath.temperature_conductivity import TabulatedConductivity


@dataclass(frozen=True)
class SlabTemperatureResult:
    """Store a slab temperature and diagnostics of the scalar inversion.

    Attributes
    ----------
    temperature_k : float
        Computed temperature at the requested position [K].
    integral_residual_w_m : float
        Signed transformed-equation residual [W/m], increasing with
        temperature. Positive means the computed temperature is too high
        in the evaluated equation; this is not a power-balance residual.
    bracket_k : tuple of float
        Final numerical temperature bracket [K]. Computed zero residuals
        give point brackets. Floating-point signs are not certified bounds.
    iterations : int
        Number of bisection updates, zero for endpoint/equal-temperature
        returns or an initially sufficiently narrow bracket.
    """

    temperature_k: float
    integral_residual_w_m: float
    bracket_k: tuple[float, float]
    iterations: int


def solve_slab_temperature(
    temperature1_k: float,
    temperature2_k: float,
    *,
    position_m: float,
    thickness_m: float,
    conductivity: TabulatedConductivity,
    temperature_tolerance_k: float = 1e-10,
    max_iterations: int = 200,
) -> SlabTemperatureResult:
    """Invert the conductivity integral at one position in a steady slab.

    Parameters
    ----------
    temperature1_k, temperature2_k : float
        Prescribed positive end temperatures within the conductivity table [K].
    position_m : float
        Distance from side 1, between zero and thickness_m inclusive [m].
    thickness_m : float
        Finite positive distance between the ends [m].
    conductivity : TabulatedConductivity
        Positive piecewise-linear conductivity as a function of temperature.
    temperature_tolerance_k : float, optional
        Finite positive stopping width of the numerical bracket [K],
        default 1e-10. This does not certify physical temperature accuracy.
    max_iterations : int, optional
        Positive maximum number of bisection updates, default 200.

    Returns
    -------
    SlabTemperatureResult
        Temperature, integral residual, numerical bracket and iteration count.

    Raises
    ------
    ValueError
        An input is invalid, required arithmetic is nonfinite or lost to
        zero, or iteration exhausts its limit or stagnates above tolerance.

    Notes
    -----
    The slab is homogeneous and isotropic, with constant area, no internal
    heating, lateral loss, contact resistance or storage. If U'=k(T), steady
    Fourier conduction gives ``U(T(x))=(1-x/L)*U(T1)+(x/L)*U(T2)``. Positive
    k gives a unique monotone temperature between the ends. Area cancels.

    The residual is evaluated using a local integral from the spatially
    nearer end. For a cold anchor it is ``integral(Tlow,T)-target``; for a
    hot anchor it is ``target-integral(T,Thigh)``, where target is the full
    positive end-to-end integral times the distance fraction to that anchor.
    Bisection stops at computed zero residual or the requested bracket width.
    Integral roundoff can change residual signs, particularly when small
    conductivity amplifies temperature error. The bracket is not a rigorous
    interval enclosure. The table's conservative range restrictions apply.
    Endpoints and equal-temperature cases return exactly after input checks.
    """
    length = _scalar(thickness_m, "thickness_m", positive=True)
    position = _scalar(position_m, "position_m")
    if not 0 <= position <= length:
        raise ValueError("position_m must lie between zero and thickness_m")
    tolerance = _scalar(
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
    first = conductivity._temperature(temperature1_k)
    second = conductivity._temperature(temperature2_k)
    if position == 0 or position == length or first == second:
        temperature = second if position == length else first
        return SlabTemperatureResult(temperature, 0.0, (temperature, temperature), 0)

    lower, upper = sorted((first, second))
    near_first = position <= length - position
    anchor = first if near_first else second
    distance = position if near_first else length - position
    fraction = _scalar(distance / length, "distance fraction", positive=True)
    target = _scalar(
        fraction * conductivity.integral(lower, upper),
        "target conductivity integral",
        positive=True,
    )
    cold_anchor = anchor == lower

    def evaluate(temperature: float) -> float:
        if cold_anchor:
            return conductivity.integral(anchor, temperature) - target
        return target - conductivity.integral(temperature, anchor)

    def result(temperature: float, iterations: int) -> SlabTemperatureResult:
        return SlabTemperatureResult(
            temperature, evaluate(temperature), (lower, upper), iterations
        )

    if upper - lower <= tolerance:
        return result(lower + (upper - lower) / 2, 0)
    for iteration in range(1, max_iterations + 1):
        middle = lower + (upper - lower) / 2
        if middle == lower or middle == upper:
            raise ValueError("Slab temperature stagnated above temperature tolerance")
        residual = evaluate(middle)
        if residual == 0:
            lower = upper = middle
            return result(middle, iteration)
        if residual < 0:
            lower = middle
        else:
            upper = middle
        if upper - lower <= tolerance:
            return result(lower + (upper - lower) / 2, iteration)
    raise ValueError("Slab temperature exceeded max_iterations")
