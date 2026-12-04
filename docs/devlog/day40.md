# D40 verification record: temperature-dependent conductivity

Date: 2026-12-04.

`TabulatedConductivity` stores positive conductivity values at positive,
strictly increasing temperature knots. It provides linear interpolation and
signed temperature integration without extrapolation. `slab_conduction_power`
uses the integral for steady one-dimensional heat flow through a homogeneous
slab with constant area, no heat generation and no lateral loss.

The independent reference evaluates rational line equations and integrates
their slope/intercept antiderivatives. It converts the supplied binary64 inputs
to exact fractions and does not use production interpolation or integration
to obtain expected values. The reference therefore differs from the production
method, which integrates clipped segments using their endpoint averages.

The frozen tables have temperature knots `(250,300,450,700,1000)` K and four
conductivity profiles in W/(m K): `(10,10,10,10,10)`, `(2,4,10,30,50)`,
`(50,30,10,4,2)` and `(2,40,3,25,10)`. Evaluation points are
`(250,275,300,375,450,575,700,850,1000)` K. These give 36 interpolation
checks and 324 ordered integral cases. Three area/thickness pairs,
`(1,1)`, `(0.01,0.002)` and `(2,0.5)` in m2 and m, give 972 power cases.

All frozen cases passed. Interpolation uses a relative tolerance of `5e-14`.
Integral and power tolerances are `1e-10 + 5e-14*abs(reference)` in W/m and W,
respectively. No difference from the rounded rational reference was observed
in these 36, 324 and 972 cases. This result applies to those tables and inputs;
it does not establish zero roundoff for arbitrary data.

For each table, the first eight evaluation points are also paired with the
next larger representable temperature. All 32 adjacent-temperature cases pass
the `5e-14` relative limit, without an absolute floor, for both integral and
power. The largest observed relative errors are `2.23e-16` for the integral
and `2.04e-16` for power, rounded upward. Supplemental tests check 12 pairs
of off-center bounds and eight near-knot evaluations with large conductivity
contrasts, against the same independent rational reference.

The analytical example uses `k(T)=1+T/100` W/(m K). Integrating from 300 to
600 K gives 1650 W/m; with area 0.02 m2 and thickness 0.01 m the heat flow
is 3300 W. Other checks cover the constant-conductivity limit, reversal,
additivity, geometry scaling, copied immutable data, the 1024-knot limit,
invalid inputs, and arithmetic overflow/underflow. Geometry scaling also
passes a finite-result case whose direct area/thickness ratio would overflow.

The final targeted suite passes 1491 tests. Its first run passed 1471 tests
with four pytest deprecation warnings about iterator-based case lists.
Those inputs were converted to tuples, and review added the 20 supplemental
reference cases. No numerical acceptance limit was changed and no failing
numerical result was discarded.
The first complete gate stopped at the Markdown code-example formatting
check before running the full test suite. The example was formatted and the
complete gate was rerun on the corrected snapshot.

These are mathematical and numerical checks of the supplied table model.
They do not measure material properties, validate the model against physical
experiments, or establish a universal error bound. Physical validation and
matched cross-tool comparison were not run. The existing network and plate
solvers retain their constant-property contracts.

Reproduce the targeted checks:

```sh
python -m pytest tests/unit/test_temperature_conductivity.py tests/verification/test_temperature_conductivity_reference.py
```
