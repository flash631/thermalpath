# Steady temperature from the conductivity integral

For a homogeneous slab with prescribed end temperatures, the conductivity
integral varies linearly with position. Positive tabulated conductivity makes
that integral strictly increasing, so each position has one temperature between
the two ends. This supports a standalone scalar inversion without changing
the constant-property network and plate solvers.

`solve_slab_temperature` uses bisection and the existing local integration
method. It integrates from the spatially nearer end to reduce cancellation
near a boundary. It reports the temperature, integral residual, numerical
bracket and update count. Area cancels from the profile for this boundary-value
problem; signed heat flow remains available through `slab_conduction_power`.

An independent test implementation integrates rational slope/intercept
primitives and applies a quadratic inverse with 80-digit decimal arithmetic.
Using a different inverse keeps these checks independent of the production
bisection. Constant-conductivity, linear-conductivity, reversed-flow and
adjacent-temperature cases check the limiting behavior. Rational integration
between calculated interior temperatures checks constant heat flow.

The bracket and residual describe numerical termination. They do not certify
the signs of rounded integrals or bound physical error. Small conductivity
amplifies integral errors when recovering temperature. Nonfinite arithmetic,
lost positive intermediates, stagnation and exhausted iterations raise errors.
No physical measurements, nonlinear spatial discretization, contact resistance,
internal heating or material-data fitting are introduced.

Equations, units and source context are in the
[conductivity documentation](../temperature_conductivity.md). Measured errors
and acceptance limits are in the [verification record](../devlog/day41.md).
