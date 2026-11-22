# D37 verification record: surface radiation

Date: 2026-11-22.

The library now evaluates signed gray-surface radiation flux and solves a
uniform steady surface balance with optional constant convection. The caller
supplies a positive-temperature bracket. Results include component fluxes,
balance residual and the final numerical bracket. Existing network and plate
equations, defaults and result structures are unchanged.

All 418 new targeted tests passed. The checks cover scalar domains, input
nonmutation, immutable results, signed exchange, zero-emissivity and equal-
temperature limits, missing anchors, failed brackets, endpoint roots,
iteration limits, stagnation and floating-point range failures.

Independent 80-digit Decimal arithmetic evaluates the unfactored fourth-power
law for 196 temperature/emissivity combinations. The flux tolerance is
`3e-14` relative plus `1e-12 W/m2` absolute. Six additional cases use the
immediately adjacent floating-point temperatures above and below 300 K,
with no absolute tolerance floor. Their largest relative error is about
`1.82e-16`, below the frozen `3e-14` limit.

The 88 manufactured equilibria span surface temperatures 280, 300, 350 and
600 K, radiation surroundings 250 and 330 K, air at 290 K, film coefficients
0, 7 and 40 W/(m2 K), and emissivities 0, 0.1, 0.8 and 1. Cases with both
exchange coefficients zero are tested separately as invalid. Independent
direct-power arithmetic supplies each prescribed input. The maximum
temperature error is about `2.15e-11 K`; maximum component-flux error is
`8.60e-10 W/m2`; maximum absolute balance residual is `9.92e-10 W/m2`.
The frozen limits are `2e-9 K` and `2e-7 W/m2` respectively.

Five further inputs, -100, 0, 100, 1000 and 10000 W/m2, use emissivity 0.8,
radiation surroundings at 270 K, air at 300 K and a film coefficient of
7 W/(m2 K). A separate 80-digit Newton iteration solves the quartic with
reference residual below `1e-60 W/m2`. The maximum temperature difference
from the production bisection result is about `3.31e-11 K`. Radiation-only
fourth-root and convection-only linear references pass the same temperature
and flux limits. No reference calls the production flux or solver to form
its expected value.

The new numerical acceptance cases all passed. The initial lint check found
three overlong lines, which formatting corrected before the passing lint
check. These tests use synthetic inputs. They do not establish physical
validation, spatial radiation support, a matched cross-tool comparison,
runtime advantage, or a general temperature-error certificate. Earlier
increments' adverse results remain unchanged.

Reproduce the targeted checks:

```sh
python -m pytest tests/unit/test_radiation.py tests/verification/test_radiation_reference.py
```
