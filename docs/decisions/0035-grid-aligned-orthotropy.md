# Grid-aligned directional conductivities

An explicit `OrthotropicConductivity` value distinguishes two directional
fields from the existing flat sequence of isotropic cell values. This keeps
the meaning of existing calls and permits independent scalar or cellwise
components. The immutable value copies sequences and validates their domains;
the plate assembly validates the cell counts.

Both plate solvers share the same assembly. Each lateral face selects the
normal component before applying the existing half-cell resistance law.
There is one conductance per shared face, which preserves opposite signed
face powers and a symmetric discrete operator. Boundary films use that same
normal component. Broad-face exchange, prescribed flux and source mapping
keep their existing meanings.

This choice covers grid-aligned diagonal conductivity on orthogonal cells.
Two-point normal resistance cannot generally represent a rotated tensor's
tangential coupling. Such inputs are outside the API. The input also provides
no through-thickness property or temperature-dependent material law.

Exact rational elimination checks the assembled model independently. Cosine
eigenmodes separate discrete reference agreement, spatial error and temporal
error. Isotropic compatibility checks require identical result objects for
equal x/y components and the corresponding legacy input.
