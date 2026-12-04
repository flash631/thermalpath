"""Synthetic temperature-dependent slab with an analytical linear-k check."""

from thermalpath import TabulatedConductivity, slab_conduction_power

material = TabulatedConductivity((200, 400, 800), (3, 5, 9))
power = slab_conduction_power(
    600, 300, thickness_m=0.01, area_m2=0.02, conductivity=material
)
print(f"Conductivity at 300 K: {material.at_temperature(300):.2f} W/(m K)")
print(f"Integral from 300 K to 600 K: {material.integral(300, 600):.2f} W/m")
print(f"Power from side 1 to side 2: {power:.2f} W")
