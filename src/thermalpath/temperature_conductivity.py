"""Positive conductivity tables and steady one-dimensional slab heat flow."""

import math
from bisect import bisect_left
from dataclasses import dataclass

from thermalpath.models import _scalar


@dataclass(frozen=True)
class TabulatedConductivity:
    """Define a positive piecewise-linear conductivity function of temperature.

    Parameters
    ----------
    temperatures_k : tuple of float
        Between 2 and 1024 finite positive, strictly increasing knots [K].
    conductivities_w_m_k : tuple of float
        Paired finite positive conductivities [W/(m K)]. Lists are also
        accepted for both inputs and copied to immutable tuples.

    Raises
    ------
    ValueError
        Inputs have invalid types, lengths, ordering or physical domains.

    Notes
    -----
    Interpolation is linear in temperature and conductivity, with no
    extrapolation, sorting, fitting or material-data validation. Positivity
    at the knots implies positivity throughout every segment. This table
    does not change the constant-property network or plate solvers.
    """

    temperatures_k: tuple[float, ...]
    conductivities_w_m_k: tuple[float, ...]

    def __post_init__(self) -> None:
        for name in ("temperatures_k", "conductivities_w_m_k"):
            values = getattr(self, name)
            if not isinstance(values, (tuple, list)) or not 2 <= len(values) <= 1024:
                raise ValueError(f"{name} must contain 2 to 1024 values")
            object.__setattr__(
                self, name, tuple(_scalar(v, name, positive=True) for v in values)
            )
        if len(self.temperatures_k) != len(self.conductivities_w_m_k):
            raise ValueError("Temperature and conductivity counts must match")
        if any(
            right <= left
            for left, right in zip(
                self.temperatures_k[:-1], self.temperatures_k[1:], strict=True
            )
        ):
            raise ValueError("temperatures_k must be strictly increasing")

    def _temperature(self, value: float) -> float:
        temperature = _scalar(value, "temperature_k", positive=True)
        if not self.temperatures_k[0] <= temperature <= self.temperatures_k[-1]:
            raise ValueError("temperature_k is outside the conductivity table")
        return temperature

    def _value(self, temperature: float) -> float:
        index = bisect_left(self.temperatures_k, temperature)
        if self.temperatures_k[index] == temperature:
            return self.conductivities_w_m_k[index]
        low, high = self.temperatures_k[index - 1 : index + 1]
        left, right = self.conductivities_w_m_k[index - 1 : index + 1]
        if left == right:
            return left
        # Compute both distances directly, avoiding 1 - weight near a knot.
        weight_left = _scalar(
            (high - temperature) / (high - low), "left weight", positive=True
        )
        weight_right = _scalar(
            (temperature - low) / (high - low), "right weight", positive=True
        )
        terms = (
            _scalar(weight_left * left, "weighted conductivity", positive=True),
            _scalar(weight_right * right, "weighted conductivity", positive=True),
        )
        return _positive_sum(terms, "interpolated conductivity")

    def at_temperature(self, temperature_k: float) -> float:
        """Evaluate conductivity within the closed table interval.

        Parameters
        ----------
        temperature_k : float
            Finite positive temperature within the supplied table [K].

        Returns
        -------
        float
            Linearly interpolated conductivity [W/(m K)]. Knots return the
            stored conductivity exactly.

        Raises
        ------
        ValueError
            The temperature is invalid or out of bounds, or a required
            positive intermediate is nonfinite or lost to zero.
        """
        return self._value(self._temperature(temperature_k))

    def integral(self, temperature_from_k: float, temperature_to_k: float) -> float:
        """Integrate conductivity with respect to temperature.

        Parameters
        ----------
        temperature_from_k, temperature_to_k : float
            Finite positive integration bounds inside the table [K].

        Returns
        -------
        float
            Signed integral [W/m], positive when the upper bound exceeds
            the lower bound. Equal valid bounds return zero.

        Raises
        ------
        ValueError
            A bound is invalid, or a required positive intermediate or
            integral is nonfinite or lost to zero.

        Notes
        -----
        Each clipped linear segment is integrated by its endpoint average
        times its temperature width. This is exact in real arithmetic;
        floating-point evaluation introduces roundoff. Local integration
        avoids subtracting large primitive values near equal bounds.
        Conservative range checks can reject a finite exact result. There
        is no uniform relative-accuracy guarantee for subnormal values.
        """
        start = self._temperature(temperature_from_k)
        end = self._temperature(temperature_to_k)
        if start == end:
            return 0.0
        lower, upper = sorted((start, end))
        points = [lower, *(t for t in self.temperatures_k if lower < t < upper), upper]
        terms = []
        for left, right in zip(points[:-1], points[1:], strict=True):
            low_k, high_k = sorted((self._value(left), self._value(right)))
            average = low_k + (high_k - low_k) / 2
            terms.append(
                _scalar(
                    (right - left) * average,
                    "conductivity integral segment",
                    positive=True,
                )
            )
        result = _positive_sum(terms, "conductivity integral")
        return result if end > start else -result


def _positive_sum(values: tuple[float, ...] | list[float], name: str) -> float:
    """Sum nonnegative contributions without hiding nonfinite results."""
    try:
        total = math.fsum(values)
    except OverflowError as exc:
        raise ValueError(f"{name} exceeds finite float range") from exc
    return _scalar(total, name, positive=True)


def slab_conduction_power(
    temperature1_k: float,
    temperature2_k: float,
    *,
    thickness_m: float,
    area_m2: float,
    conductivity: TabulatedConductivity,
) -> float:
    """Return steady slab power with temperature-dependent conductivity.

    Parameters
    ----------
    temperature1_k, temperature2_k : float
        Prescribed end temperatures inside the conductivity table [K].
    thickness_m : float
        Finite positive distance between the two ends [m].
    area_m2 : float
        Finite positive uniform cross-sectional area [m2].
    conductivity : TabulatedConductivity
        Positive piecewise-linear conductivity as a function of temperature.

    Returns
    -------
    float
        Heat flow [W], positive from side 1 toward side 2.

    Raises
    ------
    ValueError
        Inputs are invalid, interpolation/integration is out of range, or
        a nonzero result cannot be represented as a finite nonzero float.

    Notes
    -----
    For steady one-dimensional conduction in a homogeneous isotropic slab,
    Fourier's law gives ``Q = A/L * integral(T2, T1) k(T) dT``. There is no
    heat generation, lateral loss, storage or contact resistance. Positive
    conductivity gives a unique monotone temperature profile in this model;
    the profile is not returned. All inputs are checked even at equal end
    temperatures. Geometry scaling avoids intermediate overflow, but the
    table's conservative integration range restrictions still apply.
    """
    length = _scalar(thickness_m, "thickness_m", positive=True)
    area = _scalar(area_m2, "area_m2", positive=True)
    if not isinstance(conductivity, TabulatedConductivity):
        raise ValueError("conductivity must be TabulatedConductivity")
    integral = conductivity.integral(temperature2_k, temperature1_k)
    if integral == 0:
        return 0.0
    mi, ei = math.frexp(abs(integral))
    ma, ea = math.frexp(area)
    ml, el = math.frexp(length)
    try:
        magnitude = math.ldexp(mi * ma / ml, ei + ea - el)
    except OverflowError as exc:
        raise ValueError("Slab power exceeds finite float range") from exc
    magnitude = _scalar(magnitude, "slab power magnitude", positive=True)
    return math.copysign(magnitude, integral)
