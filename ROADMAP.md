# ThermalPath development roadmap

Each increment defines an engineering deliverable and acceptance criteria.
Completed items identify their actual completion date and evidence. Numerical
features require appropriate analytical references, tests, and documented limits.

- [x] D01 | resistance | Series resistance model, runnable example,
  engineering documentation, packaging, and CI.
  Acceptance: independently obtain 0.05 K/W and 363.90 K; test domains, scaling,
  zero cases and range limits; pass the complete quality gate.
  Completion date: 2026-09-15. Evidence: docs/devlog/day01.md.
- [x] D02 | models | Typed nodes, links, fixed temperatures, and SI validation.
  Acceptance: explicit identifiers and units; reject duplicates, invalid physical
  domains, missing endpoints, and ambiguous fixed-node definitions.
  Completion date: 2026-09-16. Evidence: docs/devlog/day02.md.
- [x] D03 | networks | Steady conductance-matrix network solver.
  Acceptance: an anchored hand-solved network and one series limiting case agree
  within derived tolerances; report temperatures and signed link powers.
  Completion date: 2026-09-18. Evidence: docs/devlog/day03.md.
- [x] D04 | diagnostics | Connectivity and signed heat-balance diagnostics.
  Acceptance: disconnected/unanchored components produce clear errors; source,
  sink, and link power accounting closes on independent multi-node fixtures.
  Completion date: 2026-09-19. Evidence: docs/devlog/day04.md.
- [x] D05 | io/cli | Versioned JSON cases and run-network command.
  Acceptance: document schema/units, reject unknown versions and malformed cases,
  round-trip a case, and integration-test CLI exit codes and numeric output.
  Completion date: 2026-09-20. Evidence: docs/devlog/day05.md.
- [x] D06 | transient | One-node RC response with positive heat capacity.
  Acceptance: verify the exponential step response and its initial/long-time
  limits; distinguish stored energy from boundary power.
  Completion date: 2026-09-21. Evidence: docs/devlog/day06.md.
- [x] D07 | transient | Backward-Euler networks with piecewise loads.
  Acceptance: positive capacitances, valid ordered times and load changes;
  derive the update matrix and verify a two-node reference and fixed boundaries.
  Completion date: 2026-09-22. Evidence: docs/devlog/day07.md.
- [x] D08 | verification | Transient energy accounting and time refinement.
  Acceptance: account for each step's storage/source/boundary energy and use
  at least three time steps to assess expected first-order temporal error.
  Completion date: 2026-09-23. Evidence: docs/devlog/day08.md.
- [x] D09 | grid | Rectangular structured-grid geometry.
  Acceptance: verify cell/face areas, thickness-scaled volumes, indexing,
  neighbor consistency, total domain area, and invalid dimensions.
  Completion date: 2026-09-24. Evidence: docs/devlog/day09.md.
- [x] D10 | plate | Constant-k finite-volume plate solver.
  Acceptance: fixed-temperature and insulated edges have explicit signs;
  recover a constant field and an independently derived linear profile.
  Completion date: 2026-09-25. Evidence: docs/devlog/day10.md.
- [x] D11 | plate | Piecewise material conductivity.
  Acceptance: derive resistance-consistent face conductances and verify the
  two-material 1D flux and interface temperature for unequal cell widths.
  Completion date: 2026-09-26. Evidence: docs/devlog/day11.md.
- [x] D12 | boundaries | Flux, edge convection, and face convection.
  Acceptance: use edge areas scaled by thickness, define face coefficient
  convention, and verify sign/zero-coefficient/large-coefficient limits.
  Completion date: 2026-09-27. Evidence: docs/devlog/day12.md.
- [x] D13 | sources | Rectangular heater mapping.
  Acceptance: integrate cell/heater overlaps so total prescribed power is
  preserved across nonaligned footprints and at least three grids.
  Completion date: 2026-09-28. Evidence: docs/devlog/day13.md.
- [x] D14 | diagnostics | Plate balance, residual, and singularity checks.
  Acceptance: report physical power balance separately from linear residual;
  detect unanchored zero-loss cases and reject incompatible net heating.
  Completion date: 2026-09-29. Evidence: docs/devlog/day14.md.
- [x] D15 | verification | Analytical 1D limiting plate cases.
  Acceptance: independently derive profiles/fluxes for declared boundaries,
  compare cell-location values, and justify discretization/roundoff tolerances.
  Completion date: 2026-10-03. Evidence: docs/devlog/day15.md.
- [x] D16 | verification | Manufactured 2D solution.
  Acceptance: derive forcing and boundary data independently from a smooth
  chosen temperature field; verify dimensions, derivatives, and corner handling.
  Completion date: 2026-10-05. Evidence: docs/devlog/day16.md.
- [x] D17 | verification | Three-grid spatial refinement report.
  Acceptance: use one frozen smooth benchmark/grid family, report norm errors,
  observed order and conservation; preserve unexpected order as unresolved.
  Completion date: 2026-10-06. Evidence: docs/devlog/day17.md.
- [x] D18 | plotting | Temperature, transient, and error plots.
  Acceptance: units and readable labels, correct geometry aspect ratio, shared
  comparison scales, deterministic headless export, no fabricated result images.
  Completion date: 2026-10-07. Evidence: docs/devlog/day18.md.
- [x] D19 | studies | Parameter sweeps and CSV export.
  Acceptance: bounded deterministic cases with complete inputs, units and
  failures preserved; test ordering and replay from the exported specification.
  Completion date: 2026-10-13. Evidence: docs/devlog/day19.md.
- [x] D20 | studies | Local sensitivity calculations.
  Acceptance: compare against a known derivative and at least three perturbation
  sizes; report dimensional/scaled sensitivities with validity near constraints.
  Completion date: 2026-10-14. Evidence: docs/devlog/day20.md.
- [x] D21 | uncertainty | Bounded seeded Monte Carlo inputs.
  Acceptance: validate bounds/distributions, record seed/count, reproduce samples,
  and label percentiles as conditional model outputs rather than safety bounds.
  Completion date: 2026-10-15. Evidence: docs/devlog/day21.md.
- [x] D22 | design | Candidate comparison to temperature requirements.
  Acceptance: explicit feasible alternatives, common loads/boundaries and
  requirements; preserve ties, infeasible cases and uncertainty qualifications.
  Completion date: 2026-10-16. Evidence: docs/devlog/day22.md.
- [x] D23 | comparison | Reference CSV import with provenance.
  Acceptance: require units, source/license and synthetic/experimental labels;
  reject missing or incompatible metadata and untraceable measurements.
  Completion date: 2026-10-17. Evidence: docs/devlog/day23.md.
- [x] D24 | comparison | Residuals and RMSE.
  Acceptance: verify using independent synthetic arithmetic, document matching
  coordinates/times, signed residual convention and excluded/missing rows.
  Completion date: 2026-10-18. Evidence: docs/devlog/day24.md.
- [x] D25 | case study | Electronics heat-spreader design study.
  Acceptance: freeze cases and requirements, reproduce credible predictions,
  compare feasible candidates and support a qualified engineering recommendation.
  Completion date: 2026-10-19. Evidence: docs/devlog/day25.md.
- [x] D26 | reporting | JSON and Markdown reports.
  Acceptance: include inputs/units, source revision, numerical checks, evidence
  provenance and limitations; test deterministic exports and privacy review.
  Completion date: 2026-10-20. Evidence: docs/devlog/day26.md.
- [x] D27 | app | Small Streamlit interface.
  Acceptance: controls call the existing library, show units and limitations,
  and provide results without duplicating physics or adding cloud services.
  Completion date: 2026-10-22. Evidence: docs/devlog/day27.md.
- [x] D28 | app/tests | AppTest coverage and resource limits.
  Acceptance: exercise valid/error flows, useful input messages, bounded grid
  and sample counts, and agreement with the same direct library case.
  Completion date: 2026-10-24. Evidence: docs/devlog/day28.md.
- [x] D29 | reproducibility | Fresh installation, runtime, interview notes.
  Acceptance: install into an empty environment, reproduce the documented demo,
  report measured runtime without machine identifiers and explain key decisions.
  Completion date: 2026-10-25. Evidence: docs/devlog/day29.md.
- [x] D30 | release | Final evidence audit and v0.1.0 release.
  Acceptance: audit every claim/reference, build README gallery from reviewed
  results, publish tag/release notes after required repairs and passing CI,
  and record completed release evidence.
  Completion date: 2026-10-26. Evidence: docs/devlog/day30.md and the v0.1.0 release.
- [x] D31 | networks | Explicit sparse steady-network backend.
  Acceptance: retain the dense default, physical domains and result API; verify
  independent rational/analytical cases, numerical failures and a bounded sparse
  chain without dense assembly. Report storage separately from peak memory.
  Completion date: 2026-11-04. Evidence: docs/devlog/day31.md.
- [x] D32 | plate | Explicit sparse steady-plate backend.
  Acceptance: preserve face laws and the dense default; reproduce independent
  analytical, rational and three-grid modal references with unchanged tolerances;
  verify bounded sparse storage and retain physical/linear residual diagnostics.
  Completion date: 2026-11-05. Evidence: docs/devlog/day32.md.
- [x] D33 | transient | Explicit sparse network integration with factor reuse.
  Acceptance: preserve dense behavior; verify exact reuse boundaries, rational
  variable-load updates, energy ledgers, continuous-mode refinement and bounded
  sparse assembly without dense conversion. Retain measured error and limits.
  Completion date: 2026-11-07. Evidence: docs/devlog/day33.md.
- [x] D34 | transient plate | Constant-property depth-averaged integration.
  Acceptance: preserve steady plate laws and dense behavior; verify rational
  updates, signed energies, separate time/RMS spatial refinement and bounded
  sparse reuse. Retain original maximum-error results and the 0.08 K limit.
  Completion date: 2026-11-09. Evidence: docs/devlog/day34.md.
- [x] D35 | plate materials | Grid-aligned orthotropic conduction.
  Acceptance: preserve isotropic inputs and dense defaults; verify independent
  rational states, powers and energies, directional boundaries and separate
  spatial/time refinement. Retain the failed 64-step result; the approved
  128-step study meets the unchanged 0.03 K limit.
  Completion date: 2026-11-17. Evidence: docs/devlog/day35.md.
- [x] D36 | plate contacts | Finite internal contact resistance.
  Acceptance: preserve zero-contact behavior and dense defaults; verify
  independent rational states, powers and energies, continuum interface jumps,
  transient refinement, input domains and sparse reuse with frozen tolerances.
  Completion date: 2026-11-18. Evidence: docs/devlog/day36.md.
- [x] D37 | radiation | Gray surface flux and steady surface equilibrium.
  Acceptance: use explicit temperature brackets and signed component fluxes;
  verify independent high-precision direct-power and Newton references,
  limiting cases, domain failures and numerical stopping behavior.
  Completion date: 2026-11-22. Evidence: docs/devlog/day37.md.
- [x] D38 | enclosure radiation | Closed two-surface diffuse-gray exchange.
  Acceptance: preserve explicit geometry and sign conventions; verify exact
  radiosity references, reciprocal areas and view factors, limiting cases,
  adjacent-temperature cancellation and domain/range rejection.
  Completion date: 2026-11-24. Evidence: docs/devlog/day38.md.
- [x] D39 | enclosure radiation | Prescribed-temperature multi-surface radiosity.
  Acceptance: verify closed reciprocal view factors, independent exact rational
  radiosities and signed powers, analytical limits, numerical range guards and
  a bounded dense solve. Retain energy imbalance and cancellation limitations.
  Completion date: 2026-11-25. Evidence: docs/devlog/day39.md.
- [x] D40 | material properties | Tabulated temperature-dependent conductivity.
  Acceptance: verify positive piecewise-linear interpolation and signed integrals
  with independent rational references; calculate steady slab heat flow with
  explicit signs, bounded input domains and checked numerical range. Preserve
  existing spatial models and document the absence of physical validation.
  Completion date: 2026-12-04. Evidence: docs/devlog/day40.md.
- [x] D41 | slab temperature | Steady profile from tabulated conductivity.
  Acceptance: invert the conductivity integral with explicit numerical
  diagnostics; verify independent rational/quadratic references, segment heat
  flow, analytical limits, adjacent temperatures and domain/range failures.
  Completion date: 2026-12-06. Evidence: docs/devlog/day41.md.
- [x] D42 | radial conduction | Shell power from tabulated conductivity.
  Acceptance: verify independent rational integrals and high-precision geometry,
  thin shells, adjacent temperatures, scale laws, subdivision conservation and
  numerical range checks. Retain explicit assumptions and evidence limits.
  Completion date: 2026-12-07. Evidence: docs/devlog/day42.md.
- [x] D43 | radial temperature | Steady profiles from tabulated conductivity.
  Acceptance: verify independent exact-integral and quadratic inverses,
  logarithmic/reciprocal geometry, subdivision conservation, thin shells,
  adjacent temperatures and numerical range/iteration diagnostics.
  Completion date: 2026-12-16. Evidence: docs/devlog/day43.md.
- [x] D44 | CI maintenance | Node.js 24 action compatibility.
  Acceptance: verify official immutable action references and runtime support;
  preserve workflow permissions, inputs, platform coverage and all quality
  checks; inspect distribution contents and verify the exact revision in CI.
  Completion date: 2026-12-17. Evidence: docs/devlog/day44.md.
- [x] D45 | slab convection | Tabulated conductivity with two surface films.
  Acceptance: verify independent decimal roots and rational resistance limits,
  reversed flow, insulation, area scaling, domains and iteration/range failures;
  report surface temperatures, signed flow and numerical diagnostics.
  Completion date: 2026-12-18. Evidence: docs/devlog/day45.md.
