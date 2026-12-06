"""Evaluate a synthetic steady temperature profile with variable conductivity."""

from thermalpath import (
    TabulatedConductivity,
    slab_conduction_power,
    solve_slab_temperature,
)


def main() -> None:
    """Print temperatures and signed power for an insulated-sided slab."""
    material = TabulatedConductivity((200, 400, 800), (3, 5, 9))
    for position in (0.0, 0.0025, 0.005, 0.0075, 0.01):
        result = solve_slab_temperature(
            600, 300, position_m=position, thickness_m=0.01, conductivity=material
        )
        print(
            f"x={position:.4f} m: T={result.temperature_k:.6f} K; "
            f"integral residual={result.integral_residual_w_m:.3e} W/m"
        )
    power = slab_conduction_power(
        600, 300, thickness_m=0.01, area_m2=0.02, conductivity=material
    )
    print(f"Heat flow from side 1 to side 2: {power:.6f} W")
    print("Synthetic conductivity values; no measured material validation.")


if __name__ == "__main__":
    main()
