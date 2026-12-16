# D43 verification record: radial shell temperatures

Date: 2026-12-16.

`solve_cylinder_temperature` and `solve_sphere_temperature` evaluate a steady
temperature inside a homogeneous shell with positive tabulated conductivity.
The result includes a signed conductivity-integral residual, numerical bracket
and iteration count. The model assumes purely radial conduction with prescribed
surface temperatures and excludes generation, storage, contacts and cylinder
end losses.

For `U'=k(T)>0`, radial Fourier conduction makes `U` linear in the integrated
resistance coordinate. The cylinder uses `ln(r/ri)/ln(ro/ri)`; the sphere uses
`(1/ri-1/r)/(1/ri-1/ro)`. Positivity makes the temperature unique and monotone.
Both boundary fractions are evaluated independently to retain small distances
near a surface. The existing scalar inversion uses the nearer resistance
boundary as its local integral anchor.

## Independent reference

Expected temperatures use exact rational slope/intercept antiderivatives of
the input conductivity table, 90-digit Decimal logarithmic or reciprocal
geometry, and a segment quadratic inverse. They do not call production table
integration, temperature inversion or power functions.

Knots are `(250,300,450,700,1000)` K. Four conductivity families are
`(10,10,10,10,10)`, `(2,4,10,30,50)`, `(50,30,10,4,2)` and `(2,40,3,25,10)`
W/(m K). Each end temperature independently takes values from
`(250,275,300,375,450,575,700,850,1000)` K. The radius pairs are `(1,3)` and
`(0.01,0.02)` m, with radii at fractions `(0,0.125,0.5,0.875,1)` of the
represented radial gap. Both shapes give 6480 temperature comparisons.

| Quantity | Cylinder maximum | Sphere maximum | Acceptance limit |
| --- | ---: | ---: | ---: |
| Temperature difference from reference | 4.84e-11 K | 4.83e-11 K | 1e-9 K |
| Returned integral residual magnitude | 2.214e-9 W/m | 2.120e-9 W/m | 1e-8 W/m |
| Independently evaluated residual magnitude | 2.214e-9 W/m | 2.120e-9 W/m | 1e-8 W/m |
| Numerical bracket width | 9.664e-11 K | 9.664e-11 K | 1e-10 K |

Reported maxima are rounded upward. The residual is the transformed equation's
residual, not an energy imbalance. Boundary temperatures, equal temperatures,
bracket containment and monotonicity were also checked.

The first eight temperature points were each paired with the next larger
representable float, in both directions, for all four tables, both geometries
and three interior radii. All 768 comparisons agreed with the independent
reference within one ulp, the spacing between adjacent representable values.

## Conservation and limits

Shells were split into four radial segments at gap fractions
`(0,0.25,0.5,0.75,1)`. Exact conductivity integrals of the computed endpoint
temperatures and independent Decimal radial geometry supplied each segment's
power. All four tables, both geometries, both temperature directions between
250 K and 1000 K, and both shapes gave 128 segment comparisons. Cylinder length
was 0.1 m. Pi used the decimal representation of the standard floating-point
constant; its precision is sufficient for the stated absolute power tolerance.

The largest segment/full-shell power differences were below `7.293e-9 W` for
cylinders and `3.344e-7 W` for spheres, against a `1e-6 W` limit. These checks
verify numerical consistency of constant total power.

Additional checks cover constant-conductivity log/reciprocal solutions,
linear-conductivity square-root solutions, radius scaling by `1e-200` and
`1e200`, thin shells, near-boundary radii, widely separated radii, all input
domains, immutable results, numerical range failures, tolerance contraction,
iteration exhaustion and stagnation. Thin constant-conductivity shells approach
the planar profile at relative gaps `1e-2`, `1e-4` and `1e-6`, using bounds
computed from the represented radii.

The first targeted run passed 558 tests and failed one new range-test fixture:
its selected radius gave a representable fraction near `1e-300`, so expecting
zero underflow was incorrect. The fixture was corrected to produce a fraction
near `1e-350`. The implementation and acceptance limits were unchanged. The
corrected targeted suite passed all 559 tests.

These finite comparisons do not establish an error bound for every input.
Numerical brackets exclude geometry and integral roundoff, material uncertainty
and physical-model error. Physical validation and matched external-tool
comparison were not run.

Reproduce the targeted checks:

```sh
python -m pytest tests/unit/test_radial_temperature.py tests/verification/test_radial_temperature_reference.py
```
