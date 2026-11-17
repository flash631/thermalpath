# D35 verification record: grid-aligned orthotropic plates

Date: 2026-11-17. Grid-aligned directional material support.

The implementation adds `OrthotropicConductivity` for separate positive x/y
conductivities in steady and transient plates. Existing isotropic inputs,
dense defaults, boundary conventions and result structures are retained.

Initial targeted verification passed 59 tests and failed two tests. Both
failures are the same frozen temporal accuracy criterion, one per backend.
For the insulated 6 by 4 modal case at 1 s, 64 backward-Euler steps give
approximately 0.037404459435 K maximum error against the continuous-time
solution of the discrete spatial model. The acceptance limit is 0.03 K.
The original criterion remains failed.

An independent 60-digit calculation gives 0.0374044594347331 K for that
same error. The 16/32/64-step orders are approximately 0.986758 and 0.993490.
This is expected backward-Euler truncation error for the chosen time grid.
Agreement with the discrete recurrence is within 1.4e-12 K in these cases.

The 128-step result gives approximately 0.018744052444 K;
the independent value is 0.0187440524421773 K. This additional result does
not make the original 64-step criterion pass. A separately approved amendment
extends the study to 16/32/64/128 steps and applies the unchanged 0.03 K limit
at 128 steps. All adjacent orders must remain between 0.9 and 1.1. The
64-to-128 order is approximately 0.996777. The original study and its failure
are retained; the equations, initial amplitude and integration method are
unchanged. These results support finer time steps for this fixture.

The steady spatial family uses 8 by 6, 16 by 12 and 32 by 24 grids with
cell-integrated nonnegative manufactured heating and broad-face convection.
RMS error orders are approximately 1.997221 and 1.999309. The finest maximum
error is 0.000806148492 K, below its separate 0.01 K limit. Exact rational
heterogeneous steady and transient references also passed the targeted checks.

These are synthetic numerical checks. No physical measurements, rotated
tensors, nonlinear properties, cross-tool runtime comparison or universal
accuracy claim are included.

The original complete public test run passed 2,060 tests and failed the two
temporal criteria described above. The original gate stopped before package
build. After the approved refinement amendment, all 2,062 public tests passed
with 99.55% package-wide branch-inclusive coverage. The material module and
shared plate assembly measured 100% coverage. Lint and formatting passed, and
the source distribution and wheel built successfully.

A fresh isolated environment imported the installed wheel and passed 216
archived tests covering directional materials, existing isotropic materials
and transient plates. The documented one-cell example also passed. Archive
inspection checked 257 source members against their local inputs or expected
generated metadata. These installation checks supplement the source tests.

Reproduce the 61 directional-material tests from the repository root:

```sh
python -m pytest tests/unit/test_orthotropic_plate.py tests/verification/test_orthotropic_plate_reference.py
```
