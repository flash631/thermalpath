# Grid-aligned orthotropic plates

`OrthotropicConductivity` supplies separate conductivities in the grid's x and
y directions. Use it with `solve_plate` or `solve_transient_plate`:

```python
from thermalpath import OrthotropicConductivity, RectangularGrid, solve_plate

grid = RectangularGrid((0, 2), (0, 4), 0.5)
material = OrthotropicConductivity(kx_w_m_k=2, ky_w_m_k=8)
result = solve_plate(grid, material, west_k=300, north_k=320)
print(result.temperatures_k)  # (310.0,)
```

Each component is a finite positive value in W/(m K), or a flat sequence with
one value per cell in x-first order. A scalar applies to every cell. The two
components can use different input forms. Sequences are copied to tuples, so
later edits to the input lists do not change the material. Grid lengths are
checked when solving. Existing scalar and sequence conductivity inputs still
describe isotropic material; the dense backend remains the default.

The model uses `q_x = -kx*dT/dx` and `q_y = -ky*dT/dy`, where heat-flux density
has units W/m2. The material's principal directions must align with the
rectangular grid. A rotated material generally has off-diagonal terms and
cannot be represented by entering its principal conductivities unchanged.
No rotation angle, full tensor, temperature dependence or transverse
conduction is provided. The temperature remains uniform through the thickness.

For a face normal to direction `a`, the shared conductance is

```text
G = A / (d_i/k_ai + d_j/k_aj)    [W/K]
```

Here `d_i` and `d_j` are the adjacent half-cell widths, and `A` includes the
plate thickness. Both materials must have principal axes aligned with the
same grid. This series-resistance law assumes perfect interface contact.
West/east faces use `kx`; south/north faces use `ky`. A fixed-temperature
boundary uses `G = k_a*A/d_i`. A convective edge uses
`G = A/(d_i/k_a + 1/h)`.

Prescribed flux keeps its outward-positive sign and lateral area. Broad-face
convection keeps its combined coefficient and projected area. Neither gains
an extra conductivity or thickness factor. Heater overlap integration and
the steady and transient result structures remain unchanged.

In the example, the west and north conductances are both 4 W/K. Their
reservoir temperatures are 300 and 320 K, so the cell is at 310 K; the west
outward power is 40 W and the north outward power is -40 W.

For transient plates, the same conductances enter backward Euler with
`C_i = cvol_i*V_i`. Positive capacities allow insulated transient plates.
Steady plates still need a fixed-temperature or positive-convection anchor.
Positive conductances give a symmetric graph operator; an anchor or positive
`C_i/dt` removes the constant-temperature nullspace. Large conductivity
contrasts may still lead to poor numerical conditioning.

The independent checks include rational heterogeneous cases with both
directional fields, fixed/convective/prescribed-flux boundaries, steady face
powers and transient signed energies. Separate cosine studies measure space
and time error. A small balance residual alone does not establish either
error, physical validity or suitability for a real material.

The established tensor convention is described in the
[NIST FiPy FAQ](https://pages.nist.gov/fipy/en/stable/FAQ.html).
Its [rotated diffusion example](https://pages.nist.gov/fipy/en/stable/generated/examples.diffusion.anisotropy.html)
illustrates the broader tensor case excluded here.
