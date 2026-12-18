"""Synthetic steady slab with prescribed reservoir temperatures and films."""

from thermalpath import Convection, TabulatedConductivity, solve_slab_convection


def main() -> None:
    """Print surface temperatures and signed heat flow in SI units."""
    result = solve_slab_convection(
        Convection(5, 450),
        Convection(20, 250),
        thickness_m=0.1,
        area_m2=0.3,
        conductivity=TabulatedConductivity((200, 300, 400, 600), (1, 3, 2, 5)),
    )
    print(f"Surface 1: {result.temperature1_k:.6f} K")
    print(f"Surface 2: {result.temperature2_k:.6f} K")
    print(f"Heat flux 1 to 2: {result.heat_flux_w_m2:.6f} W/m2")
    print(f"Power 1 to 2: {result.power_w:.6f} W")
    print(f"Conduction residual: {result.conduction_residual_w_m2:.3e} W/m2")


if __name__ == "__main__":
    main()
