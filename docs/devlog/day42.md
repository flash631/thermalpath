# D42 verification record: radial shell power

Date: 2026-12-07.

`cylinder_conduction_power` and `sphere_conduction_power` calculate steady total
radial heat flow from prescribed shell temperatures and positive tabulated
conductivity. Power is positive outward. The cylindrical length is explicit.
The model excludes generation, storage, contacts and cylinder end losses.

Fourier's law and radial power conservation give
`Q = 2*pi*L*integral(To,Ti) k(T)dT / ln(ro/ri)` for a cylinder and
`Q = 4*pi*ri*ro*integral(To,Ti) k(T)dT / (ro-ri)` for a sphere.
Positive conductivity makes its integral strictly increasing and gives a
unique monotone profile between the endpoints. The API returns power only.

The independent reference integrates slope/intercept conductivity primitives
using exact fractions of the input floats. Geometry is evaluated with 90-digit
Decimal arithmetic, including a Decimal logarithm and pi from the Machin
identity `16*atan(1/5)-4*atan(1/239)`. It does not call the production
interpolation, integration or heat-flow functions to obtain expected values.

The four tables use knots `(250,300,450,700,1000)` K and conductivity values
`(10,10,10,10,10)`, `(2,4,10,30,50)`, `(50,30,10,4,2)` and `(2,40,3,25,10)`
in W/(m K). Both temperatures independently range over
`(250,275,300,375,450,575,700,850,1000)` K.

Six radius/length triples `(ri,ro,L)` in metres cover ordinary, adjacent,
very small, very large and widely separated radii:
`(0.01,0.02,0.1)`, `(1,3,2)`, `(1,nextafter(1,+infinity),1)`,
`(1e-200,2e-200,3e-200)`, `(1e200,2e200,3e200)` and `(1e-200,1e200,1)`.
The sphere ignores the length coordinate. All 3888 power comparisons passed,
including 432 exact equal-temperature zero checks.

For each table, the first eight temperature points were also paired with the
next larger representable float. Both directions, six geometries and two
shapes give 768 adjacent-temperature checks. All passed.

| Comparison | Cases | Maximum observed relative difference, rounded upward | Limit |
| --- | ---: | ---: | ---: |
| Cylinder power | 1944 | 3.34e-16 | 8e-14 |
| Sphere power | 1944 | 3.34e-16 | 8e-14 |
| Cylinder, adjacent temperatures | 384 | 2.23e-16 | 8e-14 |
| Sphere, adjacent temperatures | 384 | 3.34e-16 | 8e-14 |

Relative differences exclude exact-zero references and use no absolute error
floor. These finite test families do not establish an error bound for every
valid input.

Other checks cover constant-conductivity solutions, reversal, cylinder length
scaling, common-radius scaling, the thin-wall approach to a slab, independent
constant-conductivity shell subdivision, all input domains and range failures.
Two explicit subnormal cases agree with the reference within one ulp, the
spacing between neighboring representable values. No general subnormal
relative-accuracy claim follows.

During review, the strict thin-wall check failed at a nominal thickness ratio
of `0.01`: the represented radii gave `0.010000000000000009`. The test was
corrected to compute its unchanged thickness-ratio bound from the actual input
radii. Both corrected thin-wall checks passed. The power calculation and frozen
reference tolerance were unchanged. A preliminary line-length check also
required formatting one test statement.

The radial calculation conserves integrated power by construction. The
subdivision reference checks numerical consistency; it is not experimental
validation. Physical validation and matched external-tool comparison were not
run. The caller must assess material data and the radial assumptions.

Reproduce the targeted checks:

```sh
python -m pytest tests/unit/test_radial_conduction.py tests/verification/test_radial_conduction_reference.py
```
