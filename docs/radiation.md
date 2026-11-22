# Surface radiation and steady equilibrium

`radiation_heat_flux(T, T_surroundings, emissivity)` returns net radiation
flux in W/m2, positive outward from the surface. Both temperatures use
positive kelvin. Emissivity is a constant number between zero and one.
Zero emissivity disables radiation while retaining input validation.

The model describes an opaque diffuse-gray surface facing large black
isothermal surroundings, with view factor one and a transparent medium of
refractive index one, as for vacuum or an air approximation.
Here, gray means that the same emissivity applies across thermal wavelengths;
the view factor specifies how much of the outgoing radiation sees the
surroundings. The surroundings maintain their prescribed temperature.

```text
q_r = emissivity * sigma * (T^4 - T_surroundings^4)       [W/m2]
sigma = 5.670374419e-8                                  [W/(m2 K4)]
```

The value of sigma is a rounded decimal approximation to the
[NIST CODATA value](https://physics.nist.gov/cuu/Constants/Table/allascii.txt).
Although its SI definition is exact, this stored approximation is not.
The implementation uses `(T-T_surroundings)*(T+T_surroundings)` times
`(T*T+T_surroundings*T_surroundings)` to avoid subtracting nearly equal
fourth powers. Hotter surroundings produce negative outward flux.

## A steady surface calculation

`solve_surface_equilibrium` finds one uniform surface temperature for a
prescribed signed heat input per area. It can include constant convection
to air at a different temperature from the radiation surroundings:

```text
q_r + h*(T-T_air) - q_input = 0                         [W/m2]
```

Positive `q_input` heats the surface; negative input extracts heat. All three
fluxes refer to the same area. Supply `Convection(h, T_air)` for convection,
or omit it to use radiation alone. No second face or area factor is added.

```python
from thermalpath import Convection, radiation_heat_flux, solve_surface_equilibrium

assert radiation_heat_flux(350, 300, 0.8) > 0

result = solve_surface_equilibrium(
    heat_flux_w_m2=1000,
    emissivity=0.8,
    surroundings_temperature_k=270,
    temperature_bounds_k=(1, 1500),
    convection=Convection(7, 300),
)
assert abs(result.temperature_k - 363.7917607872195) < 2e-9
assert abs(result.balance_residual_w_m2) < 2e-7
print(f"Surface temperature: {result.temperature_k:.9f} K")
print(f"Radiation outward: {result.radiation_heat_flux_w_m2:.9f} W/m2")
print(f"Convection outward: {result.convection_heat_flux_w_m2:.9f} W/m2")
```

These synthetic inputs give approximately 363.791760787 K, with radiation
553.457674489 W/m2 and convection 446.542325510 W/m2. They are a numerical
example, not measured surface properties or a validated device model.

The immutable result contains temperature, both component fluxes, their
sum minus the prescribed input, the final numerical bracket, and the number
of bisection updates. A component may be negative even when the total input
is positive. Multiply flux by the stated surface area to obtain watts.

## Brackets and failure conditions

Supply two finite positive increasing temperature bounds. The lower balance
residual must be nonpositive and the upper residual nonnegative. The solver
does not expand the bracket or guess a physically acceptable temperature
range. A failed bracket can mean that the root is elsewhere or that no
positive equilibrium exists for the supplied extraction.

At least one of emissivity or the film coefficient must be positive. For
positive temperature, the derivative of the balance is
`4*emissivity*sigma*T^3 + h`, so a bracketed root is unique in exact
arithmetic. If both exchange coefficients vanish, the balance has either
no root or no unique root, and the function rejects it.

The default stopping width is `temperature_tolerance_k=1e-10`; the default
limit is `max_iterations=200`. A computed zero residual also stops the
iteration and gives a point bracket. An exact initial endpoint needs zero
updates. The returned temperature is the midpoint of a sufficiently narrow
bracket, or the point with computed zero residual. Iteration exhaustion or
floating-point stagnation above the requested width raises `ValueError`.

## Evidence and limits

The [verification record](devlog/day37.md) covers independent 80-digit
fourth-power arithmetic, manufactured equilibria, independent Newton roots,
and radiation-only and convection-only limits. Numerical brackets use
ordinary floating-point signs; they are not certified interval enclosures.
A small bracket or residual does not bound physical modeling error. Tiny
temperature differences can be lost on input, and extremely small exchange
coefficients can make the inferred temperature sensitive to flux errors.
Subnormal arithmetic can have poor relative accuracy. Nonfinite intermediate
values and products that lose nonzero magnitude are rejected; these
conservative checks can reject a finite exact final result.

This standalone calculation does not add radiation to the network or plate
solvers. It omits storage, spatial conduction, mutual reflections between
finite surfaces, spectral effects, participating media, and temperature-
dependent properties. Emissivity, the convection coefficient, and the
uniform-temperature assumption require separate engineering justification.
No physical measurements or matched cross-tool benchmark were used.

The boundary model is also described in the official
[COMSOL surface-to-ambient documentation](https://doc.comsol.com/6.4/doc/com.comsol.help.heat/heat_ug_ht_features.09.095.html)
and [MOOSE radiation boundary documentation](https://mooseframework.inl.gov/source/bcs/ADFunctionRadiativeBC.html).
Those tools have broader capabilities. These references establish context
for the law; they are not evidence of a numerical comparison with ThermalPath.
