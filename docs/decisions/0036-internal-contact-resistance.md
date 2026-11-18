# Constant resistance on internal plate faces

An optional mapping identifies contact resistance on selected adjacent cell
pairs. This keeps cell materials separate from interface properties and
allows an interface between cells with equal conductivity. A face has one
undirected value; reversed duplicate keys are rejected to avoid ambiguous
inputs. Unspecified and zero-valued contacts retain existing behavior.

The area-specific resistance adds in series with the two half-cell
conduction resistances. The shared steady/transient assembly applies the
same law to both solvers. Positive finite conductances preserve symmetry,
opposite face powers and the existing anchor/storage uniqueness conditions.
Exterior boundary films and broad-face exchange keep their existing laws.
No interface heat capacity or contact correlation is inferred from material
conductivity.

Verification combines independently assembled exact rational systems with
a piecewise-linear continuum slab and a continuous-time two-cell mode.
Each checks a different property: discrete assembly and energy accounting,
interface resistance and geometric scaling, or temporal truncation error.
The temperature tolerances do not certify arbitrary meshes or physical
contact parameters. All new reference inputs are synthetic.
