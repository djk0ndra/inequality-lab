# Phase 1B review

The local dashboard and mathematical interface are implemented. The economic
transition remains the control model from Phase 1A. The [reference archive](../reference/phase1a.zip)
includes the initial sources and exact environment spec. The current
application uses the [updated Conda declaration](../environment.yml)
and [Apple Silicon lock](../conda-osx-arm64.lock).

## Delivered pages

| Page | Coverage |
|---|---|
| Configuration | Basic, Advanced and Research views, nine settings sections, firm profiles, editable strata and consumption anchors, opening preview, JSON import/export, saved versions, copies and comparison |
| Simulation | Explicit configuration confirmation, progress, immutable run IDs, retained results, selected KPIs and aggregate export |
| Macroeconomy | GDP, consumption, output growth, labor, prices, wages, surplus, inventories and capacity in selectable periods and units |
| Population | Four Ginis, Lorenz and histograms, tail shares, group structure, equal claims and a nominal wealth bridge for fixed opening groups |
| Business | Firm-size counts and production, price, liquidity, sales shares, concentration and individual saved observations |
| Mobility | Relative/absolute transitions and wealth quantiles, observed labor flows and ID-linked individual snapshots |
| Experiments | Multiple matched arms and seeds, explicit control differences, time series, paired effect sizes, quantiles and JSON results |
| Diagnostics | Distinct hiring constraints, unfilled vacancies, search, goods, liquidity, idle periods and account residuals |
| Mathematical model | Stable cards, variable dictionary, links to parameters and implementation, scheduler, eight shared-kernel probes and Markdown/LaTeX export |
| Documentation | Economics, accounts, assumptions, architecture, parameters, verification and roadmap |

The [parameter list](../docs/PARAMETER_REFERENCE.md) includes all active leaf
controls. Institution, investment, heterogeneous ownership and skill dynamics
are marked unavailable. Read-only classifications and alternative inventory
valuation have no transition feedback.

## Verification

- A total of 53 tests pass, including the original 34 arithmetic, accounting
  and engine checks. Additional tests cover JSON and persistent files, paired effects, model-to-equation links,
  analytical independence, missing values, complete page renders, KPI parity
  and explicit launch with no rerun on display controls.
- Three economic paths match the archived Phase 1A data exactly, including
  the default, retention with delayed wage availability, and zero firm cash.
  Comparison covers all standard periods and individual and firm snapshots.
- In the local browser, confirmed and ran the 1,000 × 10 × 36 scenario,
  opened the analytical and documentation pages, inspected the mathematical
  page, and saved a 12-run comparison of three inequality treatments.
- The final baseline month reproduced real GDP **5,536.2546**, unemployment
  **53.1%**, book Gini **0.221472**, HHI **0.102020**. The 469 posted vacancies
  were all filled. The demand and inventory plan was 541 slots below an
  unconstrained per-firm capacity reference. The payroll and price viability
  checks blocked zero slots in that month. Capacity utilization was **46.14%**.
  The slot gap is a comparison against per-firm references, not 541
  additional funded jobs.
- Both exports are tested as generated source. The machine used for review
  does not have XeLaTeX installed.

## Measured performance

Apple M2, macOS 14.6, 8 GiB, Python 3.12.16. Measurements include verified
research observations, cumulative household flows and snapshots every 12
months, plus opening and final. Compute time excludes startup, storage and
browser rendering. Save and reload describe compressed local JSON and peak
RSS includes both copies during the reload benchmark. The 36-month entries
report medians of three fresh processes and the highest measured peak memory.
The 360-month row is a single trial.

| N × F × months | Compute | Save | Reload | Peak RSS |
|---|---:|---:|---:|---:|
| 1,000 × 10 × 36 | 0.148 s | 0.066 s | 0.013 s | 54.2 MiB |
| 10,000 × 100 × 36 | 0.660 s | 0.803 s | 0.116 s | 126.1 MiB |
| 10,000 × 100 × 360 | 5.139 s | 7.605 s | 1.027 s | 328.5 MiB |

~~~sh
PYTHONPATH=src conda run --no-capture-output -n inequality-lab python benchmarks/phase1b.py
~~~

## Boundaries

The workflow completes a run with progress at verified periods. Live pause and
resume require a checkpoint protocol. Individual history is saved only at the
selected interval and at run boundaries. Paired comparisons retain monthly
aggregates and failure status without per-agent snapshots. The ownership
concentration preset is unavailable because all current shares are equal.
Model exports describe the running code and avoid equilibrium conditions.
Phase 2 requires separate approval.
