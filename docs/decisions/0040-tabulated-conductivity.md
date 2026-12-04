# Positive conductivity tables and slab heat flow

Constant conductivity cannot describe a material whose conductivity changes
over the temperature range of interest. A small standalone table supports that
dependence without changing the existing constant-property spatial solvers.

The table uses positive, strictly ordered temperature knots and positive
conductivity values, with linear interpolation and no extrapolation. This
keeps the interpolated function positive and makes its integral strictly
increasing. Tuples store copied inputs so later changes to caller-owned lists
cannot change a calculation.

For a homogeneous slab with constant area, no generation and no lateral loss,
Fourier's law gives Q = A/L times the conductivity integral from T2 to T1.
The transformed temperature is linear in position; positive conductivity
makes the temperature profile unique. No iterative nonlinear solver is needed
for the returned heat flow under these assumptions.

Interpolation uses two directly computed endpoint distances. Local segment
integration avoids cancellation from subtracting large primitive values when
the integration bounds are close. The segment mean is evaluated without adding
two possibly large conductivities. Positive contributions use compensated
summation. Binary exponent scaling avoids an overflowing A/L ratio when the
final power remains representable.

Input and arithmetic failures raise explicit errors. A table's physical
validity, interpolation error relative to actual material behavior and
uncertainty are not inferred from numerical checks. Range checks are
conservative, and relative accuracy is not guaranteed for subnormal values.

Verification uses independent rational slope/intercept antiderivatives, a
linear-conductivity analytical primitive and constant-property limiting cases.
The reference does not reuse production interpolation or integration. Adjacent
temperature tests have a relative tolerance with no absolute error floor.
No physical-validation or external-tool superiority claim follows from these tests.
