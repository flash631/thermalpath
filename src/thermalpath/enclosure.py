"""Prescribed-temperature diffuse-gray radiation in small closed enclosures."""

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike

from thermalpath.models import _scalar
from thermalpath.radiation import STEFAN_BOLTZMANN_W_M2_K4


@dataclass(frozen=True)
class EnclosureRadiationResult:
    """Store ordered surface results and separate numerical diagnostics.

    Attributes
    ----------
    radiosity_w_m2 : tuple of float
        Emitted plus reflected outward radiation [W/m2].
    irradiation_w_m2 : tuple of float
        Incident radiation [W/m2].
    net_power_w : tuple of float
        Net radiative power [W], positive leaving each surface.
    total_power_w : float
        Signed sum of net powers [W]; ideally zero for a closed enclosure.
    equation_residual_w_m2 : tuple of float
        Radiosity minus emission and reflection [W/m2], in surface order.
    condition_number : float
        Computed infinity-norm condition number of the radiosity matrix.
        This and the residual are diagnostics, not certified error bounds.
    """

    radiosity_w_m2: tuple[float, ...]
    irradiation_w_m2: tuple[float, ...]
    net_power_w: tuple[float, ...]
    total_power_w: float
    equation_residual_w_m2: tuple[float, ...]
    condition_number: float


def _array(value: ArrayLike, name: str, shape: tuple[int, ...]) -> np.ndarray:
    """Copy finite real entries without coercing strings, booleans or complex data."""
    raw = np.asarray(value, dtype=object)
    if raw.shape != shape:
        raise ValueError(f"{name} must have shape {shape}")
    return np.array([_scalar(x, name) for x in raw.flat]).reshape(shape)


def solve_enclosure_radiation(
    temperatures_k: ArrayLike,
    areas_m2: ArrayLike,
    emissivities: ArrayLike,
    view_factors: ArrayLike,
) -> EnclosureRadiationResult:
    """Solve uniform radiosities for prescribed surface temperatures.

    Parameters
    ----------
    temperatures_k : array_like, shape (n,)
        Finite positive temperatures [K], with 1 <= n <= 128.
    areas_m2 : array_like, shape (n,)
        Finite positive radiating areas [m2], in the same surface order.
    emissivities : array_like, shape (n,)
        Constant diffuse-gray emissivities in (0, 1]. Perfect reflectors are
        excluded; black surfaces are supported.
    view_factors : array_like, shape (n, n)
        F[i, j] is the fraction leaving surface i that reaches surface j.
        Entries must be in [0, 1]. Every row must sum to one within 1e-12
        absolute error. A[i]*F[i,j] and A[j]*F[j,i] must agree within 1e-12
        relative error with no absolute floor. Self-view is allowed.
        The supplied matrix is neither normalized nor symmetrized.

    Returns
    -------
    EnclosureRadiationResult
        Immutable tuples in input order, with power positive outward.

    Raises
    ------
    ValueError
        Invalid domain/shape/geometry, arithmetic outside usable float range,
        nonpositive matrix dominance margin, condition number above 1e10,
        linear-solve failure, or a nonfinite/nonpositive radiosity.

    Notes
    -----
    Solve ``[I - diag(1-epsilon) F] J = epsilon*sigma*T**4``, then
    ``G = F J`` and ``Q = A*(J-G)``. Sigma is 5.670374419e-8 W/(m2 K4).
    The model assumes opaque isothermal surfaces with uniform radiosity,
    diffuse-gray reflection, and a nonparticipating medium of refractive
    index one. Disconnected closed cavities are allowed. Geometry checks
    are necessary but do not establish that a view matrix is realizable.

    Positive emissivity gives strict diagonal dominance for exactly closed
    factors. Accepted geometry roundoff can cause energy imbalance; inspect
    total_power_w. Subtraction in net power loses relative accuracy near
    equilibrium. Range and conditioning checks are conservative, and neither
    residuals nor conditioning certify temperature or physical accuracy.
    This dense solver does not calculate geometry or unknown temperatures.
    """
    raw = np.asarray(temperatures_k, dtype=object)
    if raw.ndim != 1 or not 1 <= raw.size <= 128:
        raise ValueError("temperatures_k must contain 1 through 128 surfaces")
    n = raw.size
    temperature = _array(raw, "temperatures_k", (n,))
    area = _array(areas_m2, "areas_m2", (n,))
    epsilon = _array(emissivities, "emissivities", (n,))
    factors = _array(view_factors, "view_factors", (n, n))
    if np.any(temperature <= 0) or np.any(area <= 0):
        raise ValueError("temperatures and areas must be positive")
    if np.any(epsilon <= 0) or np.any(epsilon > 1):
        raise ValueError("emissivities must be in (0, 1]")
    if np.any(factors < 0) or np.any(factors > 1):
        raise ValueError("view factors must be in [0, 1]")
    if any(abs(math.fsum(row) - 1) > 1e-12 for row in factors):
        raise ValueError("view factors must close to one in every row")
    try:
        with np.errstate(all="raise"):
            exchange_area = area[:, None] * factors
            if np.any((exchange_area == 0) & (factors != 0)):
                raise ValueError("exchange area below float range")
            if not np.allclose(exchange_area, exchange_area.T, rtol=1e-12, atol=0):
                raise ValueError("view factors must satisfy area reciprocity")
            reflected = (1 - epsilon[:, None]) * factors
            matrix = np.eye(n) - reflected
            # Preserve the emissive anchor for nearly reflecting self-view.
            np.fill_diagonal(matrix, epsilon + (1 - epsilon) * (1 - np.diag(factors)))
            margin = np.diag(matrix) - (np.sum(reflected, axis=1) - np.diag(reflected))
            if np.any(margin <= 0):
                raise ValueError("radiosity matrix lacks positive dominance margin")
            condition = float(np.linalg.cond(matrix, p=np.inf))
            if not math.isfinite(condition) or condition > 1e10:
                raise ValueError("radiosity matrix condition number exceeds 1e10")
            emission = STEFAN_BOLTZMANN_W_M2_K4 * temperature**4
            rhs = epsilon * emission
            if np.any(rhs <= 0):
                raise ValueError("emitted radiation below float range")
            radiosity = np.linalg.solve(matrix, rhs)
            irradiation = factors @ radiosity
            power = area * (radiosity - irradiation)
            residual = radiosity - (rhs + (1 - epsilon) * irradiation)
            arrays = (radiosity, irradiation, power, residual)
            if any(not np.all(np.isfinite(x)) for x in arrays):
                raise ValueError("nonfinite enclosure result")
            if np.any(radiosity <= 0) or np.any(irradiation <= 0):
                raise ValueError("nonpositive enclosure radiosity or irradiation")
            total = math.fsum(power)
    except (FloatingPointError, OverflowError, np.linalg.LinAlgError) as exc:
        raise ValueError("enclosure arithmetic or linear solve failed") from exc
    return EnclosureRadiationResult(
        tuple(float(x) for x in radiosity),
        tuple(float(x) for x in irradiation),
        tuple(float(x) for x in power),
        total,
        tuple(float(x) for x in residual),
        condition,
    )
