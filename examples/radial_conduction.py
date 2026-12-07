"""Compare two synthetic radial shells with prescribed surface temperatures."""

import json

from thermalpath import (
    TabulatedConductivity,
    cylinder_conduction_power,
    sphere_conduction_power,
)


def main() -> None:
    """Print signed outward powers; the material values are illustrative."""
    material = TabulatedConductivity((300, 400, 600), (10, 15, 20))
    geometry = {
        "inner_radius_m": 0.01,
        "outer_radius_m": 0.02,
        "conductivity": material,
    }
    print(
        json.dumps(
            {
                "cylinder_power_w": cylinder_conduction_power(
                    600, 300, length_m=0.1, **geometry
                ),
                "sphere_power_w": sphere_conduction_power(600, 300, **geometry),
                "positive_direction": "inner to outer surface",
                "evidence": "synthetic inputs; no physical validation",
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
