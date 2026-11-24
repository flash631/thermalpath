# A closed two-surface radiation model

The API takes prescribed temperatures and returns one signed power. It uses
the two-surface enclosure resistance to account for repeated diffuse
reflections. Geometry is represented by two radiating areas and one supplied
view factor. Reciprocity sets the reverse factor, and closure sets both
self-view factors. Bounds alone do not prove that an arbitrary set of areas
and view factors represents a realizable geometry.

Starting from `J_i = e_i*sigma*T_i**4 + (1-e_i)*G_i` and
`G_i = sum_j F_ij*J_j`, elimination of the two radiosities gives the serial
resistance law. With positive emissivities, the radiosity matrix is strictly
diagonally dominant: in each row the diagonal exceeds the magnitude of the
off-diagonal by the emissivity. Its solution is unique. The serial resistance
is positive, so net power follows the temperature difference and is conserved.

The implementation evaluates `S=A1*F12`, `F21=S/A2`, and
`D=1+F12*(1-e1)/e1+F21*(1-e2)/e2`, then multiplies `S/D` by the existing
factored blackbody flux. Positive terms avoid cancellation in the denominator.
Explicit zero limits avoid division by zero for perfect reflectors. The
range checks reject arithmetic that loses nonzero magnitude rather than
quietly disabling transfer.

The reference follows a different calculation: exact rational arithmetic
forms and solves the two emitted-plus-reflected radiosity equations, then
evaluates the net outward power on each surface. It checks equation
substitution and exact conservation before comparison with production output.
Parallel-plane, concentric-sphere and black-surface limits provide additional
checks. The production solver is never used to generate an expected value.

This scope assumes uniform radiosity as well as uniform temperature. It
does not represent an arbitrary pair of open surfaces, compute view factors,
or solve a spatial radiation problem. The numerical references do not
validate material properties or establish agreement with measurements.
