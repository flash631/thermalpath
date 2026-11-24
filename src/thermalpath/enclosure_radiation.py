"""Net diffuse-gray radiation between two uniform closed-enclosure surfaces."""

import math

from thermalpath.models import _scalar
from thermalpath.radiation import _emissivity, _product, radiation_heat_flux


def two_surface_radiation_power(
    temperature1_k: float,
    temperature2_k: float,
    *,
    area1_m2: float,
    area2_m2: float,
    emissivity1: float,
    emissivity2: float,
    view_factor_12: float,
) -> float:
    """Return net radiation power in a closed two-surface enclosure.

    Parameters
    ----------
    temperature1_k, temperature2_k : float
        Finite positive uniform surface temperatures [K].
    area1_m2, area2_m2 : float
        Finite positive radiating areas [m2].
    emissivity1, emissivity2 : float
        Constant diffuse-gray emissivities in [0, 1]. Either zero gives zero
        net exchange, as a perfect reflector cannot absorb heat.
    view_factor_12 : float
        Geometric fraction of radiation leaving surface 1 that reaches
        surface 2, in [0, 1]. Reciprocity requires
        ``area1_m2 * view_factor_12 <= area2_m2``. Zero disconnects exchange.

    Returns
    -------
    float
        Net power [W], positive from surface 1 to surface 2. The net outward
        powers are Q and -Q; the corresponding fluxes are Q/A1 and -Q/A2.

    Raises
    ------
    ValueError
        Inputs violate their domains or reciprocity, an intermediate is
        nonfinite, or a nonzero product or quotient is lost to zero.

    Notes
    -----
    The two opaque surfaces form the entire enclosure, with uniform radiosity
    on each surface and a nonparticipating medium of refractive index one.
    The reciprocal view factor is F21=A1*F12/A2; self-view factors are
    1-F12 and 1-F21. No ambient or third surface is included. The caller
    supplies a geometrically justified view factor; its realizability and
    uniform-radiosity approximation are not checked from geometry.

    For positive emissivities and view factor, the law is
    ``Q = sigma*(T1**4-T2**4) / R`` with
    ``R = (1-e1)/(A1*e1) + 1/(A1*F12) + (1-e2)/(A2*e2)`` [1/m2].
    It includes repeated diffuse reflections. Evaluation uses a scaled
    positive denominator and the factored blackbody fourth-power difference,
    with sigma=5.670374419e-8 W/(m2 K4). All input domains and geometry are
    checked before returning an exact zero limit. Conservative range checks
    can reject finite exact results; subnormal results have no uniform
    relative-accuracy guarantee. This function does not solve temperatures,
    calculate geometric view factors, or establish physical validation.
    """
    temperature1 = _scalar(temperature1_k, "temperature1_k", positive=True)
    temperature2 = _scalar(temperature2_k, "temperature2_k", positive=True)
    area1 = _scalar(area1_m2, "area1_m2", positive=True)
    area2 = _scalar(area2_m2, "area2_m2", positive=True)
    emissivity1 = _emissivity(emissivity1)
    emissivity2 = _emissivity(emissivity2)
    view = _scalar(view_factor_12, "view_factor_12")
    if not 0 <= view <= 1:
        raise ValueError("view_factor_12 must be between zero and one")
    exchange_area = _product(area1, view, "view-factor area")
    if exchange_area > area2:
        raise ValueError("Reciprocity requires area1_m2 * view_factor_12 <= area2_m2")
    if (
        view == 0
        or emissivity1 == 0
        or emissivity2 == 0
        or temperature1 == temperature2
    ):
        return 0.0
    reciprocal_view = _scalar(
        exchange_area / area2, "reciprocal view factor", positive=True
    )
    resistance1 = _scalar(
        _product(view, 1 - emissivity1, "surface 1 resistance") / emissivity1,
        "surface 1 resistance",
    )
    resistance2 = _scalar(
        _product(reciprocal_view, 1 - emissivity2, "surface 2 resistance")
        / emissivity2,
        "surface 2 resistance",
    )
    try:
        denominator = math.fsum((1.0, resistance1, resistance2))
    except OverflowError as exc:
        raise ValueError("Radiative resistance exceeds float range") from exc
    effective_area = _scalar(
        exchange_area / denominator, "effective radiating area", positive=True
    )
    return _product(
        effective_area,
        radiation_heat_flux(temperature1, temperature2, 1),
        "radiation power",
    )
