# Several surfaces in a closed radiation enclosure

`solve_enclosure_radiation` calculates radiation exchange for 1 through 128
surfaces with prescribed temperatures. Supply positive temperatures in kelvin,
positive areas in square metres, constant emissivities in `(0, 1]`, and a
view-factor matrix. All arrays use the same surface order.

```python
from thermalpath import solve_enclosure_radiation

result = solve_enclosure_radiation(
    temperatures_k=[300, 400, 500],
    areas_m2=[1, 2, 3],
    emissivities=[0.2, 0.6, 1.0],
    view_factors=[
        [0, 1 / 2, 1 / 2],
        [1 / 4, 1 / 4, 1 / 2],
        [1 / 6, 1 / 3, 1 / 2],
    ],
)
print(result.net_power_w)  # W, positive leaving each surface
print(result.total_power_w)  # W, ideally zero for a closed enclosure
```

Radiosity `J` is emitted plus reflected radiation, in W/m2. Irradiation `G`
is incoming radiation, in W/m2. The solver uses

```text
J_i = epsilon_i * sigma * T_i^4 + (1 - epsilon_i) * sum_j(F_ij * J_j)
G_i = sum_j(F_ij * J_j)
Q_i = A_i * (J_i - G_i)
sigma = 5.670374419e-8 W/(m2 K4)
```

The returned immutable tuples contain `radiosity_w_m2`, `irradiation_w_m2`,
`net_power_w`, and `equation_residual_w_m2`. `total_power_w` retains the
signed sum of outward powers. `condition_number` estimates the infinity-norm
condition number of the linear system. A small residual or energy imbalance
does not establish physical accuracy.

`F[i,j]` is the fraction leaving surface i that reaches surface j. Entries
must lie in `[0,1]`. Each row must sum to one within `1e-12` absolute error,
and `A_i F_ij = A_j F_ji` must hold within `1e-12` relative error with no
absolute floor. Self-view and disconnected closed cavities are allowed.
The solver checks these conditions but does not calculate view factors or
prove that a matrix describes realizable geometry. Factors are used as
supplied, without normalization or symmetrization. Accepted geometry roundoff
can produce a small nonzero total power.

Surfaces must be opaque, isothermal and diffuse-gray, with uniform radiosity
on each surface. The intervening medium must neither absorb nor emit radiation,
and its refractive index is taken as one. Perfect reflectors, open enclosures,
specular reflection, spectral properties, participating gases and unknown
surface temperatures are outside this API. Existing network and plate solvers
do not call it automatically.

The dense solver rejects nonpositive diagonal-dominance margins, condition
estimates above `1e10`, and arithmetic outside usable floating-point range.
These are conservative guards, not error certificates. Computing net power
by subtracting `J-G` loses relative accuracy near equilibrium. For an enclosure
with exactly two surfaces, the [two-surface function](enclosure_radiation.md)
uses a factored temperature difference and has separate near-equality tests.

Verification uses independent exact rational radiosity equations, analytical
limits and synthetic input tests. See the [verification record](devlog/day39.md).
Physical validation and matched comparison with another tool have not been run.

The emission/reflection formulation follows the
[COMSOL diffuse-gray radiosity documentation](https://doc.comsol.com/6.4/doc/com.comsol.help.heat/heat_ug_theory.07.054.html).
Its [view-factor discussion](https://www.comsol.com/blogs/introduction-to-computing-radiative-heat-exchange)
states reciprocity and closed-cavity row sums. These references support the
equations; no COMSOL execution or numerical comparison is claimed.
