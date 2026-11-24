# Radiation exchange between two surfaces

`two_surface_radiation_power` calculates net heat transfer between two opaque,
diffuse-gray surfaces that form a closed enclosure. It includes repeated
reflections and returns watts, positive from surface 1 to surface 2. Both
temperatures are prescribed; the function does not solve for an equilibrium
temperature.

```python
from thermalpath import two_surface_radiation_power

power_w = two_surface_radiation_power(
    600.0,
    300.0,
    area1_m2=1.0,
    area2_m2=4.0,
    emissivity1=0.2,
    emissivity2=0.7,
    view_factor_12=1.0,
)
assert abs(power_w - 1348.9939701704895) < 1e-9
print(f"Heat transferred from surface 1 to surface 2: {power_w:.6f} W")
```

This example can represent concentric spheres with outer radius twice the
inner radius, using the specified radiating areas. Surface 1 sees only
surface 2. The reverse view factor is 0.25, and the outer surface sees
itself over the remaining fraction. The example is synthetic.

## Inputs and assumptions

Temperatures must be finite and strictly positive in kelvin. Areas must be
finite and positive in square metres. Emissivities and the supplied view
factor must be finite real scalars in [0, 1]. Boolean values are rejected.

The view factor `F12` is the fraction of radiation leaving surface 1 that
directly reaches surface 2. Reciprocity gives `F21 = A1*F12/A2`, which must
also lie in [0, 1]. The function rejects `A1*F12 > A2`; it does not clip an
inconsistent input. The self-view factors are `1-F12` and `1-F21` because
the two surfaces form the entire enclosure. A pair of finite plates exposed
to an external environment generally needs additional surfaces or ambient
terms and does not meet this closure assumption.

Each surface has constant temperature, emissivity and radiosity. Radiosity
means the total emitted and reflected radiation leaving unit area. Uniform
temperature alone does not ensure uniform radiosity in an arbitrary shape.
The caller must justify that approximation and the geometric view factor.
The intervening medium neither absorbs, emits nor scatters radiation and
has refractive index one. Specular reflection, wavelength-dependent behavior
and external illumination are outside this model.

## Equation and signs

For positive emissivities and view factor, define the radiative resistance

\[
R = \frac{1-\epsilon_1}{A_1\epsilon_1}
  + \frac{1}{A_1F_{12}}
  + \frac{1-\epsilon_2}{A_2\epsilon_2},
\qquad
Q = \frac{\sigma(T_1^4-T_2^4)}{R}.
\]

Here `R` has units 1/m2 and `Q` has units W. This resistance relates
blackbody emissive powers, so its units differ from a conduction resistance
in K/W. The constant is the rounded value
`sigma = 5.670374419e-8 W/(m2 K4)`.

The outward powers are `Q` at surface 1 and `-Q` at surface 2. Their outward
fluxes are `Q/A1` and `-Q/A2`. Reversing the temperatures reverses the sign.
Relabeling the complete surfaces, including areas, emissivities and the
reciprocal view factor, also reverses the power.

Equal temperatures, either zero emissivity, or a zero view factor return
zero after input and geometry checks. A perfect reflector cannot absorb
heat, so its presence forces zero net transfer in this closed two-surface
model. If both surfaces are perfect reflectors, radiosity is undetermined
but net transfer remains zero. Zero view factor is the disconnected limit.

For large parallel planes with equal reference areas and `F12=1`, the law
reduces to `Q/A = sigma*(T1**4-T2**4)/(1/e1+1/e2-1)`. For concentric spheres,
use their actual inner and outer areas with `F12=1` from inner to outer.
For two black surfaces, it reduces to `Q=A1*F12*sigma*(T1**4-T2**4)`.

## Numerical behavior and evidence

The calculation uses a positive scaled denominator and a factored fourth-
power difference to reduce cancellation near equal temperatures. It rejects
nonfinite intermediates and nonzero products or quotients that round to
zero. These conservative checks can reject a finite exact answer at extreme
inputs. Subnormal floating-point results have no uniform relative-accuracy
guarantee. Input uncertainty and model error are not estimated.

An independent exact-rational implementation solves the two radiosity
equations and checks both surface powers and conservation. All 720 frozen
grid cases and 30 adjacent-temperature cases passed their stated tolerances;
the [verification record](devlog/day38.md) gives inputs, errors and reproduction
commands. No physical measurements or matched cross-tool benchmark were run.
The function is standalone and does not add radiation terms to network or
plate solvers.

## References

- [COMSOL 6.3: radiative thermal resistor theory](https://doc.comsol.com/6.3/doc/com.comsol.help.heat/heat_ug_theory.07.038.html)
  describes the two-surface enclosure resistance and geometric reductions.
- [COMSOL 6.3: diffuse-gray radiosity](https://doc.comsol.com/6.3/doc/com.comsol.help.heat/heat_ug_theory.07.051.html)
  defines radiosity, irradiation and gray-surface assumptions.
- [Sandia Aria User Manual 5.20: radiation](https://www.sandia.gov/files/sierra/Aria_Users_5_20/theory/radiation.html)
  describes the enclosure net-radiation model and closed-enclosure view-factor
  sums. Its form-factor discussion distinguishes material effects from geometry.
- [NIST 2022 CODATA constants](https://physics.nist.gov/cuu/Constants/Table/allascii.txt)
  supplies the Stefan-Boltzmann constant. The decimal used here is rounded.
