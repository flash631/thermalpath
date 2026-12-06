# D41 verification record: steady slab temperature

Date: 2026-12-06.

`solve_slab_temperature` calculates the temperature at one position inside a
homogeneous slab with positive tabulated conductivity, prescribed end
temperatures, constant area, no internal heating and no lateral loss.
It returns an immutable temperature result with the integral-equation residual,
numerical bracket and iteration count. The existing heat-flow API is unchanged.

Steady Fourier conduction gives a constant heat flux. If `U'=k(T)`, then
`U(T(x))=(1-x/L)*U(T1)+(x/L)*U(T2)`. Positive conductivity makes this equation
strictly increasing in temperature, with a unique solution between the ends.
Bisection evaluates local integrals from the spatially nearer boundary.
The integral residual has units W/m, while heat flow has units W.

The independent reference uses exact rational slope/intercept antiderivatives
and 80-digit Decimal quadratic inversion. It does not call the production
interpolation, integration or solver to obtain expected values. The four
tables use knots `(250,300,450,700,1000)` K and conductivity values
`(10,10,10,10,10)`, `(2,4,10,30,50)`, `(50,30,10,4,2)` and `(2,40,3,25,10)`
in W/(m K). Both end temperatures are independently chosen from
`(250,275,300,375,450,575,700,850,1000)` K, and positions are
`x/L=(0,0.125,0.5,0.875,1)` with `L=1` m.

All 1620 temperature checks passed. The maximum absolute temperature difference
was below `4.69e-11` K against the frozen `1e-9` K limit. The largest absolute
integral residual was below `1.86e-9` W/m against the `1e-8` W/m limit. The
largest final bracket width was below `9.67e-11` K, satisfying the `1e-10` K
stopping width. Reported maxima are rounded upward. Endpoint and equal-end
returns were exact, and the returned profiles were monotone within the end
temperatures.

For each table, the first eight reference temperatures were also paired with
the next larger representable float. Both directions and three interior
positions gave 192 checks. All passed the one-ulp limit, with a maximum error
of one ulp. An ulp is the spacing between nearby representable floating-point
numbers. A request narrower than that spacing was separately checked to raise
a stagnation error when no interior value could be represented.

Heat-flow consistency was checked at five positions for each table, using
250 and 1000 K in both directions, `L=0.01` m and `A=0.02` m2. Independent
rational integration between each pair of calculated temperatures gave 32
segment-power comparisons. The largest difference from the exact global power
was below `1.36e-8` W, within the frozen `1e-6` W limit.

All 460 targeted tests passed on their first run. Other checks cover the
linear-conductivity square-root solution, constant conductivity, reversal,
geometry scaling, table knots, tolerance contraction, immutable results,
validation even at zero limits, arithmetic range, iteration exhaustion and
stagnation. No frozen acceptance criterion was changed.

The first source-archive inspection failed because the explicit distribution
inventory omitted the new solver, tests, example and engineering records.
Those files were added to the inventory before rebuilding and repeating the
checks. This packaging failure did not change the numerical acceptance limits.

These results verify the specified mathematical model and selected floating-point
calculations. A numerical bracket does not certify rounded residual signs;
small conductivity can amplify integral errors. The method retains the table's
conservative range restrictions. Physical validation and matched external-tool
comparison were not run. Material provenance and uncertainty remain the
caller's responsibility.

Reproduce the targeted checks:

```sh
python -m pytest tests/unit/test_slab_temperature.py tests/verification/test_slab_temperature_reference.py
```
