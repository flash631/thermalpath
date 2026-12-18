# D45: solve the two-film slab through its heat flux

The prescribed-surface slab functions do not determine the surface temperatures
when both faces exchange heat with reservoirs. A separate scalar solve supplies
those temperatures and the common heat flux for positive tabulated conductivity.

Eliminate the surface temperatures using the two film laws and solve the
conductivity-integral equation in flux magnitude. Its derivative is strictly
negative for positive films and conductivity, so bisection has one root between
zero flux and the two-film limit. Mapping the result back to the original side
order preserves the signed heat-flow convention.

Return both the numerical flux bracket and the conductive mismatch. Require
flux and implied surface-temperature width criteria together. A computed zero
residual may terminate earlier, but does not certify an exact mathematical root.
Floating-point limits remain explicit. A single insulated face has an exact
zero-flow solution; two insulated faces are rejected because their temperature
is undetermined.

Keep this standalone calculation separate from existing network and plate
assembly. Independent decimal primitives and exact resistance references test
the new equations without calling production routines for expected results.
