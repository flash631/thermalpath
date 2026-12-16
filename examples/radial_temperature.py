"""Evaluate temperatures inside two synthetic radial shells."""

import json
from dataclasses import asdict

from thermalpath import (
    TabulatedConductivity,
    solve_cylinder_temperature,
    solve_sphere_temperature,
)


def main() -> None:
    """Print shell temperatures and numerical diagnostics in SI units."""
    material = TabulatedConductivity((300, 400, 600), (10, 15, 20))
    geometry = {
        "inner_radius_m": 0.01,
        "outer_radius_m": 0.02,
        "radius_m": 0.015,
        "conductivity": material,
    }
    print(
        json.dumps(
            {
                "cylinder": asdict(solve_cylinder_temperature(600, 300, **geometry)),
                "sphere": asdict(solve_sphere_temperature(600, 300, **geometry)),
                "evidence": "synthetic inputs; no physical validation",
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
