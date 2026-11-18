# D36 verification record: internal plate contacts

Date: 2026-11-18.

Both plate solvers now accept finite nonnegative area-specific contact
resistance on selected internal cell faces. Scalar and cellwise isotropic
conductivity, grid-aligned orthotropy, dense defaults, boundary conventions
and result structures are preserved. Zero and omitted contact resistance
give exactly the same results as the existing perfect-contact path.

All 96 new targeted tests passed. A separate selection of 233 existing plate,
orthotropic-material and transient reference tests also passed. The new
checks cover invalid mappings and scalar values, both contact orientations,
input nonmutation, floating-point limits, small/large resistance, anchors,
temperature domains and sparse factor reuse across step and call changes.

The independent four-cell rational reference includes unequal cell widths,
orthotropic conductivity, four contact faces and mixed boundaries. Exact
substitution and exact conservation are checked before converting reference
values to floating point. Both backends meet absolute tolerances of
`2e-10 K` for temperature, `5e-9 W` for powers, `5e-9 J` for step energies
and `2e-8 W/J` for aggregate balance. The measured steady aggregate imbalance
is approximately `1.38e-13 W`. These are fixture-specific numerical budgets.

The continuum slab has two conductivities, an interface at a fixed physical
location and a prescribed contact jump. Both axes pass on 2, 4 and 8 cells,
as well as an unequal-width grid. The cell-center temperatures, face powers
and reconstructed interface jump meet the same frozen absolute tolerances.
The exact piecewise-linear profile gives no general spatial-order estimate.

The isolated two-cell transient fixture has unit cell volumes and face area,
conductivity `2 W/(m K)`, contact resistance `1.5 m2 K/W` and each cell's
heat capacity `2 J/K`. Starting at 320 and 300 K, its continuous-time
discrete-spatial solution is `310 +/- 10*exp(-t/2) K`. At 2 s, backward Euler
with 128 steps has maximum temperature error approximately `0.014323694311 K`,
below the frozen `0.02 K` limit. A separate 60-digit decimal calculation
gives `0.0143236943104983 K`. The 16/32/64/128-step study has adjacent orders
approximately 0.981712, 0.990734 and 0.995336, inside its 0.9 to 1.1 interval.
Every sampled state also agrees with the independently evaluated discrete
recurrence within `2e-10 K`. Energy closure is checked separately.

No new acceptance test failed. No measured material data, physical validation,
cross-tool benchmark, runtime advantage or nonlinear contact model is claimed.
Earlier increments' retained adverse results are unchanged.

Reproduce the new checks from the repository root:

```sh
python -m pytest tests/unit/test_plate_contacts.py tests/verification/test_plate_contact_reference.py
```
