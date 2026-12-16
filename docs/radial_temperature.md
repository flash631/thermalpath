# Temperatures inside radial shells

`solve_cylinder_temperature` and `solve_sphere_temperature` calculate the steady
temperature at one radius between prescribed shell surfaces. They use a positive
[conductivity table](temperature_conductivity.md) that can vary with temperature.
The material is homogeneous and isotropic, and conduction is purely radial.
The model excludes internal generation, storage, contact resistance and
cylinder end losses. A solid sphere with zero inner radius is excluded.

## Inputs and example

| Input | Unit | Required domain |
| --- | --- | --- |
| `inner_temperature_k`, `outer_temperature_k` | K | Positive, within the conductivity table |
| `inner_radius_m` | m | Positive |
| `outer_radius_m` | m | Greater than the inner radius |
| `radius_m` | m | Between the inner and outer radii, inclusive |
| `conductivity` | W/(m K) versus K | A `TabulatedConductivity` instance |
| `temperature_tolerance_k` | K | Positive numerical bracket width; default `1e-10` |
| `max_iterations` | updates | Positive integer; default `200` |

All scalar inputs must be finite real numbers; booleans, strings and complex
numbers are rejected. Cylinder length cancels from the temperature equation.
Use the [radial power functions](radial_conduction.md) when total watts are
needed. All inputs are checked before exact boundary or equal-temperature
returns.

```python
from thermalpath import (
    TabulatedConductivity,
    solve_cylinder_temperature,
    solve_sphere_temperature,
)

material = TabulatedConductivity((300, 400, 600), (10, 15, 20))
geometry = {
    "inner_radius_m": 0.01,
    "outer_radius_m": 0.02,
    "radius_m": 0.015,
    "conductivity": material,
}
cylinder = solve_cylinder_temperature(600, 300, **geometry)
sphere = solve_sphere_temperature(600, 300, **geometry)
print(cylinder.temperature_k, sphere.temperature_k)
# Approximately 446.3081693 K and 421.8252702 K.
```

The table is synthetic and has no experimental calibration. Run
`python examples/radial_temperature.py` to print both results as JSON, including
their numerical diagnostics.

## Equations and uniqueness

Let `U(T)` be any primitive of conductivity, so `dU/dT=k(T)`. It has units W/m.
Steady source-free Fourier conduction gives `Q=-A(r)*dU/dr`, with constant
total power `Q`. Integrating between the surfaces gives

```text
U(T(r)) = (1-s) U(Ti) + s U(To)

Cylinder: s = ln(r/ri) / ln(ro/ri)
Sphere:   s = (1/ri - 1/r) / (1/ri - 1/ro)
```

Here `s` is a dimensionless radial resistance coordinate. Since conductivity
is positive, `U` is strictly increasing. Every radius has a unique temperature
between the two boundary values, and the profile is monotone. Total power is
constant, while heat flux varies with the cylinder or sphere surface area.

For constant conductivity, these equations reduce to logarithmic and
inverse-radius temperature profiles. [MIT Unified Engineering, section
16.5](https://web.mit.edu/course/16/16.unified/www/FALL/thermodynamics/notes/node119.html)
derives these limits and the cylinder's approach to a planar slab. The
temperature-dependent extension follows by integrating `k(T) dT` in Fourier's
law. These functions do not solve a transient or multidimensional problem.

## Results and numerical limits

The immutable `RadialTemperatureResult` contains:

- `temperature_k`: the temperature at `radius_m`.
- `integral_residual_w_m`: a signed residual of the transformed equation. It
  increases with temperature; a positive value means the computed temperature
  is too high in the evaluated equation. It is not a heat-balance residual.
- `bracket_k`: the final numerical temperature bracket. A computed zero
  residual produces a point bracket.
- `iterations`: the number of bisection updates.

The solver calculates each boundary's resistance fraction directly, then
inverts a local conductivity integral from the nearer boundary in resistance
coordinates. This boundary need not be the nearest in metres. Computing both
fractions avoids cancellation near a surface. Cylinder logarithms use `log1p`
of the relative radial gap when finite; widely separated radii use a difference
of logarithms. Sphere fractions use scaled radial differences.

Bisection stops at a computed zero residual or the requested bracket width.
The bracket does not include geometric roundoff, conductivity-integration
roundoff, uncertain material data or errors in the physical assumptions. It is
not a certified interval or a guarantee of physical temperature accuracy.

An invalid domain, nonfinite arithmetic, a positive interior fraction or target
lost to zero, exhausted iterations, or stagnation above tolerance raises
`ValueError`. The conductivity table's conservative range restrictions also
apply. Some finite mathematical answers can be rejected. Very small subnormal
values have reduced precision, and thin shells need distinct representable
radii. An error tolerance below floating-point temperature spacing can cause
stagnation rather than a narrower bracket.

The [verification record](devlog/day43.md) reports exact-integral and
high-precision geometry/inverse comparisons, adjacent temperatures, subdivision
conservation and numerical limits. Physical validation and matched external
solver comparisons were not run.
