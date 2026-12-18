# Slab conduction with two surface films

`solve_slab_convection` finds the steady heat flux and both surface temperatures
of a homogeneous slab with temperature-dependent conductivity. Each face exchanges
heat with a prescribed reservoir through a constant film coefficient. Supply
`Convection` objects for the films and a `TabulatedConductivity` for the material.

```python
from thermalpath import Convection, TabulatedConductivity, solve_slab_convection

material = TabulatedConductivity((200, 300, 400, 600), (1, 3, 2, 5))
result = solve_slab_convection(
    Convection(5, 450),
    Convection(20, 250),
    thickness_m=0.1,
    area_m2=0.3,
    conductivity=material,
)
print(
    f"Surface temperatures: {result.temperature1_k:.6f}, {result.temperature2_k:.6f} K"
)
print(f"Heat flux: {result.heat_flux_w_m2:.6f} W/m2")
print(f"Power: {result.power_w:.6f} W")
```

This synthetic example gives surface temperatures of approximately 309.448273 K
and 285.137932 K, a heat flux of 702.758635 W/m2 and power of 210.827591 W.
Flux and power are positive from side 1 to side 2. Swapping the complete boundary
objects swaps the surface temperatures and reverses the signs. Area changes
power but does not change flux or surface temperatures.

## Equations and domain

With thickness `L`, surface temperatures `T1,T2`, reservoir temperatures
`Ta1,Ta2`, positive film coefficients `h1,h2` and flux `q`,

```text
T1 = Ta1 - q/h1
T2 = Ta2 + q/h2
integral from T2 to T1 of k(T) dT = q*L
Q = area*q
```

Conductivity uses W/(m K), film coefficients use W/(m2 K), length uses metres,
area uses m2 and all temperatures use kelvin. Both reservoir temperatures must
lie within the closed conductivity-table interval, even for disabled films.
The table is interpolated without extrapolation or fitting.

The model assumes steady one-dimensional conduction, constant cross-sectional
area, positive isotropic conductivity and uniform conditions over each face.
It excludes internal generation, side losses, radiation, contact resistance and
heat storage. Film coefficients are inputs; the function does not calculate
airflow or convection correlations.

For positive films, the hot-to-cold flux lies between zero and
`(Thot-Tcold)/(1/hhot+1/hcold)`. Increasing this flux lowers the hot surface and
raises the cold surface. The conductive integral therefore decreases, while
`q*L` increases, giving a unique root. For constant conductivity, the result
reduces to `q=(Ta1-Ta2)/(1/h1+L/k+1/h2)`.

One zero film coefficient represents an insulated face: the slab reaches the
other reservoir temperature and carries zero heat. Two insulated faces do not
determine an absolute temperature and raise `ValueError`. Equal reservoirs give
exact zero flow after all input validation.

Use `solve_slab_temperature` with the returned surface temperatures to calculate
an interior temperature under the same slab assumptions.

## Numerical evidence and limits

Bisection stops at a computed zero residual or when both the flux bracket and
the implied surface-temperature brackets meet their requested widths. Defaults
are 1e-9 W/m2 and 1e-10 K. The result includes the bracket, iteration count and
`conduction_residual_w_m2`, defined as conductive flux at the returned surfaces
minus the returned flux. Film mismatches can be checked separately as
`h1*(Ta1-T1)-q` and `h2*(T2-Ta2)-q`.

The brackets use floating-point signs and are not certified error intervals.
Small film drops can be lost when subtracting nearby temperatures; high
conductivity or small thickness can amplify surface roundoff in the conduction
residual. Conservative arithmetic checks reject nonfinite or lost nonzero
products, quotients and integrals. Iteration exhaustion or stagnation above
tolerance also raises `ValueError`. There is no uniform relative-accuracy
guarantee near zero flow or for subnormal numbers.

Tests compare 162 cases with independent 80-digit decimal antiderivatives and
root solves, plus 24 exact-rational constant-conductivity resistance cases.
The decimal family includes conductivity changes across knots, unequal films,
three thicknesses and both heat-flow directions. Domain, insulation, scaling,
iteration and arithmetic-range cases are also checked. These are synthetic
numerical checks. Independent physical validation and matched comparisons with
another thermal solver have not been run.

The governing assumptions follow the
[MIT steady-conduction derivation](https://web.mit.edu/16.unified/www/FALL/thermodynamics/notes/node117.html)
and [thermal resistance treatment](https://web.mit.edu/16.unified/www/FALL/thermodynamics/notes/node118.html).
The distinction between temperature-dependent conductivity and a constant
convective film law is also described in
[COMSOL's equation discussion](https://doc.comsol.com/6.3/doc/com.comsol.help.heat/heat_ug_modeling.06.35.html).
These references support the equations and assumptions; they are not validation
of this implementation.
