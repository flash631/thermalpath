# Radial conduction through shells

`cylinder_conduction_power` and `sphere_conduction_power` calculate steady heat
flow through one homogeneous shell with prescribed inner and outer surface
temperatures. Conductivity comes from a positive
[temperature-dependent table](temperature_conductivity.md). Both functions
return total power in watts, positive from the inner surface to the outer one.

The model assumes purely radial conduction, uniform surface temperatures, an
isotropic material, and no heat generation, storage or contact resistance.
The cylinder also excludes heat loss through its ends. These functions do not
calculate convection coefficients, temperatures of surrounding fluids, or a
temperature profile. The existing network and plate solvers are unchanged.

The separate [shell temperature functions](radial_temperature.md) evaluate a
temperature profile using the same material and radial assumptions.

## Inputs and example

| Input | Unit | Required domain |
| --- | --- | --- |
| `inner_temperature_k`, `outer_temperature_k` | K | Positive, inside the conductivity table |
| `inner_radius_m` | m | Positive |
| `outer_radius_m` | m | Greater than the inner radius |
| `length_m` (cylinder only) | m | Positive axial length |
| `conductivity` | W/(m K) versus K | A `TabulatedConductivity` instance |

All scalar inputs must be finite real numbers. Booleans, strings and complex
numbers are rejected. Equal temperatures return zero after validating all
inputs. A solid sphere with zero inner radius is outside this shell model.

```python
from thermalpath import (
    TabulatedConductivity,
    cylinder_conduction_power,
    sphere_conduction_power,
)

material = TabulatedConductivity((300, 400, 600), (10, 15, 20))
geometry = {
    "inner_radius_m": 0.01,
    "outer_radius_m": 0.02,
    "conductivity": material,
}
cylinder_w = cylinder_conduction_power(600, 300, length_m=0.1, **geometry)
sphere_w = sphere_conduction_power(600, 300, **geometry)
print(cylinder_w, sphere_w)  # approximately 4305.7421 W and 1193.8052 W
```

The material values are synthetic, with no experimental calibration. Run
`python examples/radial_conduction.py` for the same inputs as a JSON example.

## Equations and conservation

Let `ri` and `ro` be the radii, `Ti` and `To` the surface temperatures, and
`I = integral(To, Ti) k(T) dT`, in W/m. Steady Fourier conduction gives
`Q = -A(r) k(T) dT/dr` with constant total power `Q`. Integration gives:

```text
Cylinder: Q = 2 pi L I / ln(ro / ri)          [W]
Sphere:   Q = 4 pi ri ro I / (ro - ri)        [W]
```

The cylinder has area `2 pi r L`; the sphere has area `4 pi r^2`. Total power
is conserved at every radius. Heat flux, in W/m2, changes with the local area.
Reversing the two temperatures reverses the power. Since conductivity is
positive, its temperature integral is strictly increasing. This gives a unique
monotone temperature profile between the prescribed ends, although the API
returns only power.

For constant conductivity these expressions reduce to the usual shell
resistance equations. The derivation and thin-wall limit for constant
conductivity are described in [MIT Unified Engineering, section 16.5](https://web.mit.edu/course/16/16.unified/www/FALL/thermodynamics/notes/node119.html).
Replacing `k*(Ti-To)` by the conductivity integral follows by separating the
same Fourier equation when conductivity depends on temperature alone.

## Numerical behavior and evidence limits

For thin cylinders, the implementation evaluates the radial logarithm as
`log1p((ro-ri)/ri)`. When that ratio overflows, it uses the difference of the
radius logarithms, whose separation is then large. Mantissa/exponent scaling
keeps geometry products from overflowing or underflowing before the final
power is formed. A nonzero power that overflows or rounds to zero raises
`ValueError`.

The conductivity table retains its conservative integration range checks.
A finite exact answer can therefore still be rejected. Subnormal results
(very small floating-point values with reduced precision) have no general
relative-accuracy guarantee. Very thin shells also require radii precise enough
to represent their separation.

The [verification record](devlog/day42.md) covers independent exact integrals,
high-precision radial geometry, adjacent temperatures and radii, scale laws,
shell subdivision, the thin-wall limit, and domain/range failures. These are
checks of a mathematical model and its implementation. Physical validation and
matched comparisons with other simulation tools were not run. Material
provenance, uncertainty and applicability remain the caller's responsibility.
