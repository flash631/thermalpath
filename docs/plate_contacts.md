# Internal plate contact resistance

Both `solve_plate` and `solve_transient_plate` accept
`contact_resistance_m2_k_w`, a mapping from neighboring cell-index pairs to
area-specific contact resistance in m2 K/W. This represents a thin interface
that impedes heat flow and has no heat capacity of its own. The resistance
is prescribed by the caller and remains constant during the calculation.

```python
from thermalpath import RectangularGrid, solve_plate

grid = RectangularGrid((0, 0.01, 0.03), (0, 0.02), 0.002)
result = solve_plate(
    grid,
    (10, 20),
    west_k=330,
    east_k=300,
    contact_resistance_m2_k_w={(0, 1): 0.001},
)
assert abs(result.temperatures_k[0] - 325) < 2e-10
assert abs(result.temperatures_k[1] - 305) < 2e-10
assert abs(result.face_powers_w[0][1] - 0.4) < 5e-9
```

These inputs are synthetic. The interface area is `0.02*0.002 = 0.00004 m2`.
The total area-specific resistance across both materials and the interface
is `0.01/10 + 0.001 + 0.02/20 = 0.003 m2 K/W`. The 30 K imposed difference
therefore gives 10,000 W/m2, or 0.4 W through the plate. Cell-center
temperatures are 325 and 305 K. The interface temperatures on its two sides
are 320 and 310 K, giving a 10 K contact jump. Interface temperatures are
derived here from the steady one-dimensional profile; the result object
returns cell temperatures and face powers.

## Inputs and indexing

Use the grid's x-first flat indices. A pair must share a lateral face;
diagonal cells, row-wrap pairs, equal indices and indices outside the grid
are rejected. Integer types are accepted, but Boolean and floating-point
indices are not. Keys must be two-element tuples. Either `(i, j)` or `(j, i)`
is accepted. Supplying both orientations is an error, even when their values
are equal or zero. The input mapping is copied during assembly.

Each value must be finite and nonnegative. An omitted pair or a zero value
means perfect contact and preserves the previous evaluation path exactly.
There is no infinite-resistance/disconnected-face input. If a contact
conductance cannot be represented as a finite positive float, the solve
raises `ValueError`. Rebuild the mapping when changing the mesh so that it
still describes the intended physical interfaces.

This parameter is area-specific resistance, **not total resistance in K/W**.
For a known total face resistance `R_total`, supply `R_total*A`. For a known
positive contact heat-transfer coefficient `h_contact` in W/(m2 K), supply
`1/h_contact`. Do not multiply by area a second time.

## Face law and conservation

For neighboring cell centers separated by half widths `d_i` and `d_j`,

```text
G_ij = A / (d_i/k_i + R_contact + d_j/k_j)    [W/K]
Q_i_to_j = G_ij * (T_i - T_j)               [W]
T_interface_i - T_interface_j = Q_i_to_j * R_contact / A    [K]
```

Here `A` is the lateral face area including plate thickness. Use the normal
conductivity component for [orthotropic materials](orthotropic_plate.md).
The two half-cell drops and the contact jump add to the center-to-center
temperature difference. One conductance is used for each shared face, so
its powers are equal and opposite and cancel in the global heat balance.

Steady calculations still require a fixed-temperature or positive-convection
anchor. Finite positive contact conductances preserve the connected graph.
In transient calculations, positive cell heat capacities make the
backward-Euler system unique even for insulated plates. The interface adds
no storage term. Its transfer appears in cell energy accounting and cancels
from the aggregate energy balance. Sparse factor reuse follows the existing
rule: only consecutive exactly equal computed time steps within one call.

## Verification and limits

Independent exact rational elimination checks a four-cell case with unequal
cell widths, directional materials, contact on both axes, fixed and
convective boundaries, imposed flux, broad-face convection and a heater.
Both steady powers and transient signed energy records are checked.
A two-material slab checks the continuum profile and contact jump on three
grids and an unequal-width grid, along both coordinate directions. These
linear profiles are exact limiting cases and do not establish a general
spatial convergence order. A separate two-cell mode tests temporal error
against the continuous-time solution of the fixed spatial model.
See the [verification record](devlog/day36.md) for tolerances and results.

The model excludes exterior/broad-face contacts, contact heat storage,
pressure or roughness correlations, radiation, changing contact area,
nonlinear resistance and nonmatching meshes. Very large resistance or strong
material contrasts can cause poor conditioning. Small residuals and passing
synthetic tests do not establish temperature accuracy for arbitrary inputs
or validity against physical measurements. Real contact parameters need
independent supporting measurements or a justified material model.

The distinction between area-specific layer resistance and total resistance
is also described in the official
[COMSOL Thermal Contact documentation](https://doc.comsol.com/6.4/doc/com.comsol.help.heat/heat_ug_ht_features.09.100.html).
That product includes contact models outside this implementation's scope;
no comparison of numerical performance is made here.
