# ThermalPath

ThermalPath is a Python library for checking thermal design calculations in
electronics cooling. It is intended for engineers and students who want clear
units, reproducible examples, and evidence they can inspect.

The library implements a steady series-resistance calculation, typed network
inputs with SI validation, a steady conductance-matrix network solver, and
connectivity and signed heat-balance diagnostics, versioned JSON cases, and a
network command. It also evaluates a one-node thermal RC step response and
backward-Euler networks with piecewise constant loads.
Step energy reports and fixed time-refinement examples separate discrete
conservation from temporal error; see [transient verification](docs/transient_energy.md).
Rectangular grid geometry provides cell centers, areas, volumes and neighbors;
see [the geometry API](docs/grid.md).
A steady plate solver supports uniform or cellwise isotropic conductivity,
fixed-temperature, insulated, prescribed-flux and convective edges, plus
combined broad-face convection; see [the plate API](docs/plate.md),
[piecewise materials](docs/plate_materials.md) and
[boundary conventions](docs/plate_boundaries.md). Rectangular heater inputs
use [cell overlap integration](docs/sources.md). Each solved plate reports
[physical power balance and separate matrix residuals](docs/plate_diagnostics.md).
Use `solve_plate(..., backend="sparse")` for sparse matrix assembly and solving;
the dense backend remains the default. The [sparse plate record](docs/devlog/day32.md)
reports independent reference checks and bounded storage measurements.
Use `OrthotropicConductivity(kx_w_m_k=..., ky_w_m_k=...)` for separate
grid-aligned conductivities in steady or transient plates; see
[directional materials](docs/orthotropic_plate.md) for inputs and limits.
Both plate solvers also support prescribed finite
[internal contact resistance](docs/plate_contacts.md) between adjacent cells.
The standalone [surface radiation API](docs/radiation.md) evaluates gray
radiation flux and solves a uniform steady surface balance with optional
convection and an explicit temperature bracket.
The [two-surface enclosure API](docs/enclosure_radiation.md) calculates
signed radiation power between two prescribed diffuse-gray surfaces,
including mutual reflections and a supplied reciprocal view factor.
The [multi-surface enclosure solver](docs/enclosure.md) computes radiosity,
incoming radiation and net outward powers for up to 128 prescribed-temperature
surfaces with a supplied closed, reciprocal view-factor matrix.
The [temperature-dependent conductivity API](docs/temperature_conductivity.md)
interpolates positive conductivity tables and integrates steady heat flow through
a uniform slab with prescribed end temperatures and no lateral loss. It also
calculates the temperature at a chosen position by inverting that integral.
The [radial conduction API](docs/radial_conduction.md) uses those tables to
calculate signed total heat flow through a cylindrical or spherical shell
with prescribed surface temperatures and purely radial conduction.
The [shell temperature API](docs/radial_temperature.md) also evaluates the
temperature at an interior radius, with a numerical bracket and residual.
A synthetic [heat-spreader study](docs/case_study.md) compares three plate
thicknesses under nominal and stress loads, with numerical checks and a
qualified recommendation for further evaluation. Reports
and a small local Streamlit interface are available. See
[ROADMAP.md](ROADMAP.md) for the development record and
[v0.1.0 release notes](docs/releases/v0.1.0.md) for the release scope.

## Numerical gallery

These figures reproduce synthetic benchmarks using the included examples.
They show computed results and analytical references, with no measured data.

![Finite-volume and continuum cell-centre temperatures on a 60 by 40 mm plate, using a shared kelvin scale](docs/gallery/temperature.png)

The manufactured plate uses a 16 by 12 grid. Both panels use identical cell
locations and color limits. The maximum temperature error is about 0.125127 K;
similar colors alone do not establish agreement.

![Backward-Euler and analytical RC temperatures from 0 to 20 seconds](docs/gallery/transient.png)

For a 20 s time constant, the 1 s backward-Euler step remains below the
analytical heating curve. At 20 s the temperature difference is about 0.090100 K.
Markers are evaluated samples; connecting lines guide the eye.

![Mean, RMS and maximum temperature errors on three spatial grids](docs/gallery/errors.png)

Both grid spacings halve together. Maximum-error orders are about 1.60020 and
1.82593; the finite results are preserved. The [gallery record](docs/gallery/README.md)
contains the replay command, plotted inputs and hashes. See the
[release evidence audit](docs/release_audit.md) for the claim boundaries.

## Install

Python 3.12 is the tested baseline. From the repository root on Windows:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.lock
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation .
.\.venv\Scripts\python.exe examples\series_stack.py
```

No activation or execution-policy change is needed. Portable equivalents:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.lock
.venv/bin/python -m pip install --no-deps --no-build-isolation .
.venv/bin/python examples/series_stack.py
```

The lock contains third-party packages only. It records tested versions, with
platform markers for platform-specific dependencies. The network solver uses
NumPy; plate calculations and plotting use SciPy and Matplotlib.
The series-path physics uses the standard library. The `app` extra provides
Streamlit for the optional local worksheet.
No package registry publication is implied by this repository's package name.

For a fresh-environment reproduction, checked demo runtime, and engineering
discussion notes, see [reproducibility](docs/reproducibility.md).

## A runnable calculation

```python
from thermalpath import conduction_resistance, series_temperature

r_tim = conduction_resistance(50e-6, 5.0, 2e-4)
temperature_k = series_temperature(318.15, 15.0, [1.0, r_tim, 2.0])
print(temperature_k)  # 363.9 K
```

| Quantity | Value | Unit |
| --- | ---: | --- |
| Interface layer resistance | 0.05 | K/W |
| Total series resistance | 3.05 | K/W |
| Heat input | 15 | W |
| Temperature rise | 45.75 | K |
| Source temperature | 363.90 | K |
| Source temperature for presentation | 90.75 | °C |

These are synthetic illustrative inputs, not measurements or device specifications.
The headless example prints JSON with a unit for each numerical result.

## Equations and assumptions

For a layer of thickness `L`, conductivity `k`, and cross-sectional area `A`,

```text
R = L / (k A)                    [K/W]
T_source = T_ambient + P sum(R)   [K]
```

The same prescribed power flows through every resistance to a fixed-temperature
sink. Conductivity and geometry are constant. Each resistance must represent a
distinct part of this path. There is no storage, parallel heat loss, or feedback
from temperature to power. See [theory](docs/theory.md) for the derivation and
the depth-averaged plate formulation.

For transient network inputs, interval load conventions, and a runnable example,
see [backward-Euler networks](docs/transient_networks.md).
`solve_transient(..., backend="sparse")` reuses one sparse factorization across
consecutive exactly equal computed time steps within a call. The dense default
is unchanged. See the [verification record](docs/devlog/day33.md) for reuse,
independent time-response checks and storage limits.
`solve_transient_plate` adds constant cell heat storage to the depth-averaged
plate model, with dense or explicit sparse integration and signed step-energy
records. See [transient plates](docs/transient_plate.md) for inputs, a runnable
example and the limits of time stepping and through-thickness averaging.
For the steady source-free plate, run `python examples/steady_plate.py`.
Its [independent references](docs/plate.md#independent-references) cover constant
fields, unequal-cell linear profiles and a rational two-dimensional case.

## Verification and a design decision

An independent exact-rational calculation gives `R_TIM = 1/20 K/W` and
`T_source = 3639/10 K`. Tests compare the implementation to these references,
check signed heat balance, split a layer into two equivalent layers, and exercise
scaling, zero inputs, invalid domains, and floating-point range limits.
[Verification](docs/verification.md) explains the tolerances;
[the D01 devlog](docs/devlog/day01.md) records executed checks.

For these inputs, the interface contributes only `0.05 / 3.05 ≈ 1.64%` of the
total resistance. Even an ideal zero-resistance interface reduces the source
temperature by only `15 × 0.05 = 0.75 K`. This supports examining the other
resistances first **within this illustrative model**. It does not establish a
safe product temperature or a hardware recommendation. The later heat-spreader
study is described in [case study](docs/case_study.md).

## API, CLI, and app

The calculation API contains `conduction_resistance` and `series_temperature`.
Both use SI units and raise `ValueError` for invalid numeric inputs or
unrepresentable calculated outputs. Internally, absolute temperatures are kelvin.
Celsius conversion occurs only when presenting the example.

`Node`, `Link`, and `Network` define immutable network inputs. Node powers are
signed watts, conductances are positive W/K, and prescribed temperatures are
positive kelvin. Constructors reject invalid domains, duplicate IDs, missing
endpoints, and conflicting boundary definitions. See [network inputs](docs/models.md)
for a complete example and the limits of structural validation. These records
do not solve temperatures or establish that a steady solution exists.

`solve_steady(network)` solves small constant-conductance networks and returns
`SteadyResult.temperatures_k` and `SteadyResult.link_powers_w` dictionaries by ID.
Choose `solve_steady(network, backend="sparse")` for sparse assembly and a
SciPy sparse factorization. The dense backend remains the default. See the
[sparse verification record](docs/devlog/day31.md) for analytical checks and
bounded matrix-storage measurements.
Every unknown node must have a path to a fixed-temperature boundary. Positive
link power flows from `node_a` to `node_b`. See [steady networks](docs/networks.md)
for a runnable example, the governing equations, and numerical limits. Independent
hand-solved references are recorded in the [D03 devlog](docs/devlog/day03.md).

`check_connectivity(network)` identifies anchored components and names groups
with missing temperature boundaries. `heat_balance(network, result.link_powers_w)`
reports node residuals, signed reservoir powers, and total heat input/output.
Check the node residuals even when the global balance is zero. See
[diagnostics](docs/diagnostics.md) for the sign convention and a runnable example.

`loads_case` and `dumps_case` read and write version-1 JSON network inputs.
Run `thermalpath run-network examples/cases/heater.json` after installation,
or use `python -m thermalpath.cli run-network examples/cases/heater.json`.
The command prints temperatures, signed link powers, and heat-balance diagnostics
as JSON. See [case format and exit codes](docs/cases.md) and the
[local Streamlit worksheet](app/README.md).

`rc_step` evaluates the closed-form response of a single body with positive heat
capacity and resistance to a fixed reservoir. `RCResult` separates stored energy
change in joules from boundary heat flow and storage rate in watts. See the
[RC response](docs/transient.md) for equations, a runnable example, references
and floating-point limits.

## Run the checks

```powershell
.\.venv\Scripts\python.exe scripts\check.py
.\.venv\Scripts\python.exe -m pytest
```

The gate runs Ruff lint and format checks, pytest with branch measurement and
at least 90% combined coverage over every implemented package module, then a
wheel/source build. Tests cover the public API, numerical reference, headless
example, and quality-gate driver. Examples and tests restrict numerical thread
pools to one.

The same gate is configured for standard GitHub-hosted Windows and Ubuntu
runners, with read-only workflow permissions. Inspect the actual run for the
source revision being assessed; a configured workflow alone is not execution
evidence.

## Limits and contribution

This release predicts prescribed series paths, steady lumped networks, and a
one-node response and network transients with constant properties and fixed boundary
temperatures.
It also solves small plates with uniform or cellwise conductivity,
perfect contact at aligned material faces, prescribed edge temperatures,
flux or convection, and rectangular heater inputs. Heater footprints are
integrated over cell overlaps to preserve their prescribed power; see
[heater mapping](docs/sources.md) and `examples/rectangular_heaters.py`.
The [one-dimensional verification cases](docs/plate_1d.md) compare temperatures
and signed heat flows with analytical profiles. Run `python examples/plate_1d.py`
to see why an exact heat balance can coexist with a continuum temperature error.
The [manufactured two-dimensional benchmark](docs/manufactured_plate.md)
derives smooth forcing and compatible edge data from a chosen polynomial
field. Run `python examples/manufactured_plate.py` for its fixed-grid comparison.
The [three-grid refinement report](docs/plate_refinement.md) gives temperature
error norms, both observed orders and conservation for that frozen benchmark.
Run `python examples/plate_refinement.py` to reproduce every cell and summary.
The [plotting helpers](docs/plotting.md) export temperature maps, transient
histories and spatial error curves with SI labels and common comparison scales.
Run `python examples/thermal_plots.py thermal-plots` with a new output directory
to generate three figures, their numerical inputs and content hashes.
The [network sweep helpers](docs/studies.md) export bounded parameter products
with full SI inputs, preserved failures and replay from CSV. Run
`python examples/network_sweep.py network-sweep.csv` to generate nine cases.
The [local sensitivity helper](docs/sensitivity.md) reports temperature
derivatives across supplied perturbation sizes and retains invalid stencils.
Run `python examples/network_sensitivity.py` for an analytical comparison.
The [bounded uncertainty helper](docs/uncertainty.md) samples independent
uniform input ranges with explicit seeds and retains every case and failure.
Run `python examples/network_uncertainty.py` for conditional temperature
percentiles and a separate example with invalid sampled temperatures.
The [candidate comparison helper](docs/design.md) checks named link alternatives
under common loads, boundary temperatures and upper temperature requirements.
Run `python examples/network_candidates.py` for retained ties, borderline
results, unmet requirements and a failed solve, with nominal-only qualifications.
The [reference importer](docs/comparison.md) requires declared SI units,
source/license records and synthetic or experimental labels, with metadata
bound to the exact CSV bytes. Run `python examples/reference_import.py` for the
bundled synthetic arithmetic fixture. Import acceptance checks structure and
supplied declarations; it does not authenticate measurements or validate a model.
The [reference comparison](docs/comparison.md#signed-residuals-and-rmse) computes
predicted-minus-reference residuals and equal-row RMSE at exact location/time
matches, retaining missing rows, exclusions and unused predictions. Run
`python examples/reference_comparison.py` for a synthetic arithmetic example.
The [report exporter](docs/reporting.md) preserves supplied inputs, units,
results, numerical checks, source declarations and limitations in deterministic
JSON and Markdown. Run `python examples/heat_spreader_report.py` for the complete
synthetic study report. Source revision is explicit and defaults to `unknown`.
The [local worksheet](app/README.md) provides a Streamlit interface to a
three-node steady heat path, with SI inputs, temperatures and signed heat
accounting. It uses the existing network library.
It does not predict
airflow or convection coefficients, perform physical validation, or guarantee
device safety. Finite-precision representability checks do not establish
engineering accuracy. Read [limitations](docs/limitations.md) before using a
result to guide a design.

Contribution guidance is in [CONTRIBUTING.md](CONTRIBUTING.md). The release is
licensed under [MIT](LICENSE), with attribution to ThermalPath contributors.

The [slab convection solver](docs/slab_convection.md) finds both surface
temperatures and signed heat flow for tabulated conductivity and two constant
surface films. Run `python examples/slab_convection.py` for a synthetic example.

## References

- [NASA: verification and validation](https://www.grc.nasa.gov/www/wind/valid/tutorial/overview.html)
  distinguishes numerical verification from physical validation.
