# D38 verification record: two-surface radiation

Date: 2026-11-24.

The standalone `two_surface_radiation_power` function returns net watts
between two prescribed diffuse-gray surfaces forming a closed enclosure.
It accepts positive temperatures and areas, constant emissivities, and one
supplied geometric view factor. Reciprocity constrains the reverse factor.
The law includes repeated reflection and preserves exact zero limits.

An independent exact-rational reference solves the two radiosity equations
and evaluates both outward powers. Exact substitution checks both equations;
the two powers sum to zero exactly. The 720-case grid uses each temperature
in {150, 300, 600, 1500} K, each emissivity in {0.2, 0.7, 1}, and these
`(A1 [m2], A2 [m2], F12)` triples:

- `(1, 1, 1)`
- `(1, 4, 1)`
- `(3, 2, 0.5)`
- `(0.125, 8, 0.25)`
- `(2, 3, 0.25)`

All 720 cases pass the bound `1e-9 W + 5e-14*abs(reference power)`.
The largest absolute error is about `1.16e-10 W`. Among nonzero powers,
the largest relative error is about `3.56e-16`. Reference inputs represent
the actual binary64 values exactly; the reference constant is the stated
decimal sigma, independent of its production floating-point representation.

Thirty additional cases use the immediately adjacent binary64 temperatures
above and below 300 K, emissivity pairs `(0.2,0.7)`, `(1,0.2)`, `(1,1)`,
and all five geometries. All pass `5e-14` relative tolerance with no absolute
floor. The largest relative error is about `2.51e-16`; none loses its nonzero
power. These cases check cancellation near thermal equilibrium.

Further tests cover parallel-plane and concentric-sphere references,
emissivity and view factors down to `1e-12`, black-surface limits, perfect
reflectors, equal temperatures, disconnected exchange, signed reciprocity,
area scaling, monotonicity, invalid scalars, impossible geometry bounds and
arithmetic-range rejection. All input domains remain checked when exchange
is disabled. Tests use only small synthetic fixtures.

The initial numerical run passed all 857 tests then present. The initial
lint/format checks found two overlong source lines and a reference-expression
formatting issue; formatting corrected them. Additional tests exercise
surface relabeling and a small-product range failure. No numerical acceptance
failure was found, and no frozen tolerance was changed.
The final targeted run passed all 862 tests.

These checks establish agreement for the stated mathematical model and test
inputs. Physical validation and matched cross-tool comparison were not run.
Uniform radiosity, constant diffuse-gray properties and a closed two-surface
enclosure remain model assumptions. No runtime or superiority claim is made.

Reproduce the targeted checks:

```sh
python -m pytest tests/unit/test_enclosure_radiation.py tests/verification/test_enclosure_radiation_reference.py
```
