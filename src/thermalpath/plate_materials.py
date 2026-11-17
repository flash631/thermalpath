"""Positive, grid-aligned directional conductivity for depth-averaged plates."""

from collections.abc import Sequence
from dataclasses import dataclass

from thermalpath.models import _scalar


@dataclass(frozen=True)
class OrthotropicConductivity:
    """Specify the diagonal in-plane conductivity in the grid's coordinates.

    Parameters
    ----------
    kx_w_m_k, ky_w_m_k : float or sequence of float
        Finite positive conductivity [W/(m K)] in the x and y directions.
        Each component may be uniform or contain one value per cell in
        x-first order. Sequences are copied to tuples; the solver checks
        their lengths against its grid.

    Notes
    -----
    The principal directions must align with the rectangular grid. There are
    no off-diagonal terms, rotated axes or through-thickness conduction.
    Interfaces follow cell faces and have perfect thermal contact. Properties
    remain constant in time and independent of temperature.
    """

    kx_w_m_k: float | Sequence[float]
    ky_w_m_k: float | Sequence[float]

    def __post_init__(self) -> None:
        for name in ("kx_w_m_k", "ky_w_m_k"):
            value = getattr(self, name)
            if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
                if not value:
                    raise ValueError(f"{name} conductivity sequence must not be empty")
                checked = tuple(_scalar(v, name, positive=True) for v in value)
            else:
                checked = _scalar(value, name, positive=True)
            object.__setattr__(self, name, checked)
