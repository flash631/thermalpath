# Prescribed-temperature enclosure radiosity

The two-surface exchange law cannot represent a third reflecting surface.
A separate dense radiosity solve extends prescribed-temperature calculations
to small closed enclosures while keeping the existing two-surface API intact.

For positive emissivities and exactly closed nonnegative view factors,
`M = I - diag(1-epsilon) F` has positive diagonal entries, nonpositive
off-diagonal entries and strictly positive row dominance margins equal to
epsilon. It is nonsingular, including for disconnected closed components.
The nonnegative solution is bounded by the extreme blackbody emissive powers.
Reciprocity and closure cancel every contribution in the sum of outward powers.
The implementation retains the computed imbalance instead of forcing zero.

The diagonal is evaluated as `epsilon + (1-epsilon)*(1-F_ii)` to retain a
small emissive anchor when a surface mostly sees itself. This is algebraically
equivalent to `1-(1-epsilon)*F_ii`. A single self-viewing surface with emissivity
`1e-100` checks that its radiosity remains the blackbody emissive power.

The model excludes zero emissivity to avoid introducing unanchored reflecting
components and their separate uniqueness rules. The surface limit is 128.
The condition estimate is bounded at `1e10`; nonpositive numerical dominance
margins are rejected. These checks do not establish a universal error bound.
Input closure and reciprocity checks retain their stated finite tolerances,
and no geometric correction is applied silently.

Independent exact rational elimination checks three- and four-surface systems.
The reference does not call the production solver or NumPy linear algebra.
Analytical black-surface, isolated-surface and rank-one cases test additional
structure. The two-surface reduction is a secondary compatibility check.

The prescribed temperatures are inputs. This increment does not integrate
nonlinear temperature equations or add spatial radiation to conduction solvers.
Physical measurements and matched external-tool runs remain absent.
