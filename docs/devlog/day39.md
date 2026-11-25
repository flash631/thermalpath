# D39 verification record: multi-surface radiation

Date: 2026-11-25.

`solve_enclosure_radiation` solves prescribed-temperature diffuse-gray
radiosities in closed enclosures containing 1 through 128 surfaces. Results
retain incoming radiation, outward net powers, equation residuals, total
power imbalance and a matrix condition estimate.

The independent reference uses exact rational Gauss-Jordan elimination.
One geometry has areas `(1,2,3)` m2 and view-factor rows
`(0,1/2,1/2)`, `(1/4,1/4,1/2)` and `(1/6,1/3,1/2)`.
The other has four equal areas and all view factors equal to `1/4`.
Both satisfy exact reciprocity and closure. Each exact solution has total
outward power equal to zero.

For each geometry, temperatures use three profiles: all 300 K,
`300+100*i` K, and `1200-150*i` K for zero-based index i. Emissivities use
four profiles: all 1, all 1/2, all 1/10000, and the first n entries of
`(1/5,3/5,1,2/5)`. Common-area scales are 1/8, 1 and 8, giving 72 cases.
The exact reference uses sigma = 5670374419/10^17 W/(m2 K4).

All 72 cases pass the frozen radiosity/irradiation bound
`2e-7 W/m2 + 2e-12*abs(reference)` and the power bound
`2e-7 W + 2e-12*abs(reference)`. Their total-power magnitude is below
`1e-6 W`. Separate tests check black surfaces, isolated surfaces, disconnected
cavities, surface permutations, the existing two-surface law and an analytical
128-surface rank-one system. Domain and range tests include invalid geometry,
poor conditioning, arithmetic failure and failed linear solves.

The largest absolute radiosity and irradiation errors are about
`4.62e-8 W/m2`. The largest absolute power error is `1.41e-10 W`,
the largest total-power magnitude is `1.75e-10 W`, and the largest
equation residual magnitude is `1.46e-11 W/m2`. The final targeted run
passes 132 tests, including the small-emissivity self-view regression.

Initial test execution encountered a numerical-library import error when
coverage targeted a submodule, duplicate test-module basenames, and an
incorrect positional call to the keyword-only two-surface API. Test names
and that call were corrected; package-wide coverage is used by the complete
quality gate. Initial lint/format findings were corrected. No numerical
acceptance limit was changed. Review also replaced a subtractive matrix
diagonal with an equivalent form that preserves small emissive anchors.
The first archive replay found the new files missing from the explicit source
distribution inventory. Six manifest entries corrected that omission; the
corrected snapshot receives a new full check and isolated installed replay.

These tests verify the specified mathematical model for the stated cases.
They do not validate physical geometry, surface-uniformity assumptions or
measured heat transfer. Physical validation and matched cross-tool comparison
were not run. Near-equilibrium relative power accuracy is not claimed.

Reproduce the targeted checks:

```sh
python -m pytest tests/unit/test_enclosure.py tests/verification/test_enclosure_reference.py
```
