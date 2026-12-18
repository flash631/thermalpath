# D45: tabulated slab conductivity with convection

Added `solve_slab_convection` and immutable `SlabConvectionResult`. The calculation
returns both surface temperatures, signed heat flux and power, a conduction
residual, a numerical bracket and an iteration count. It supports constant
surface films, bounded positive conductivity tables and one insulated face.

The scalar equation is continuous and strictly monotone for two positive films.
The constant-conductivity limit reduces to three resistances in series. Equal
reservoirs and a single insulated face return exact zero heat flow. Two insulated
faces are rejected because no absolute slab temperature is determined.

All 162 frozen decimal-reference cases passed. Maximum surface-temperature
discrepancy was below 4.05e-11 K; maximum flux discrepancy was below
4.16e-10 W/m2. The largest conduction mismatch was below 1.49e-8 W/m2 and
the largest film mismatch below 5.46e-12 W/m2. Another 24 cases checked exact
rational constant-conductivity resistances. The focused suite passed 237 tests.

An initial stagnation test instead reached an allowed computed zero residual.
The retained failure identified a fixture problem; a different thickness
exercises stagnation without changing the solver or the acceptance tolerances.

These checks establish numerical agreement for the stated synthetic cases.
They do not establish physical validation, general relative accuracy near zero
flow, safety, or comparative performance against another solver. The model
excludes generation, side losses, radiation, storage and contact resistance.
