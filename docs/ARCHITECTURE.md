# Architecture and implementation sequence

Phase 1A supplies a headless engine, scenario contracts and inspection data.
Phase 1B provides a Russian local Streamlit and Plotly interface. Create modules as their
responsibilities become executable.

## Direction of dependencies

The local UI submits validated, immutable scenario values to an experiment runner.
The runner constructs state and independent random streams, calls a headless
monthly transition, sends verified observations to analytics and passes results
to a storage adapter. The engine never imports the UI, database or plotting stack.
A run must work without a network connection after environment setup.

| Planned location | Owns | Boundary |
|---|---|---|
| src/inequality_lab/config | versioned Pydantic scenario and cross-field validation | reject unknown keys and unreachable initial conditions |
| engine/state, households, firms | typed NumPy arrays, initialization, stable IDs | one authoritative copy of each stock |
| behavior/functions, consumption | pure curves, persistent offsets, funded budgets | no mutation of cash or ownership |
| markets/labor, goods | candidate sampling, matching, proposed trades | emit allocations with participant IDs and quantities |
| engine/accounting | ledger, goods and claim changes, atomic batch validation | sole writer for settlement, explicit revaluations |
| engine/scheduler, simulation | stage order, clock, step and run | publish only verified closes |
| analytics | distribution, macro, concentration, mobility, validation | read-only snapshots and independent reconciliation |
| experiments | paired scenarios, later sensitivity and replications | no behavioral logic |
| storage | manifests, snapshots, later Parquet batches and DuckDB queries | append verified periods, support restart |
| app.py and ui | Russian labels, later English resources, diagnostics and plots | consume actual results, mark unavailable measures |

Add government, equity trading, education and investment modules with their
accounting counterparts. A versioned scenario describes economic inputs.
A separate run configuration controls storage, diagnostics and replication.
Changing snapshot cadence must leave the economy identical.

## Transition and failure semantics

Proposed interfaces are initialize(config, streams) → state,
step(state, policy_t, streams) → verified state and period report, and
run(config, sink) → manifest. Order follows [Model](MODEL_SPECIFICATION.md).
For each stage freeze inputs, propose actions, aggregate requests by payer and
seller, validate resources, post once and reconcile. Use bounded working buffers
or a reversible journal. On failure retain the previous valid checkpoint and
report seed, month, stage, affected IDs, expected and observed totals and residual.
A failed month must never appear as a complete result. Retry from identical
inputs and stream state. Separate diagnostic output from scientific observations.

## Reproducibility and data layout

- Store float64 quantities and CU, integer IDs and explicit masks for missing
  observations. Keep an ID-to-slot mapping when firms exit. Use a shared vector
  for identical portfolios and sparse owner lists otherwise. Reduce dividends
  by owner, validate fractions by firm. Keep cohorts and historical IDs stable.
- Specify NumPy generator and algorithm version in the manifest when introduced.
  Derive streams from the master seed and fixed numeric mechanism IDs. Key draws
  by replication, month, round, stable entity and purpose. Never use process hash
  or scenario label for paired shocks. Use deterministic reduction and tie order.
  Save stream state or sufficient counters for exact restart on the same stack.
- Store model version, Git revision and dirty diff digest, environment builds,
  platform, resolved scenario, units, seed map, treatment, achieved initial
  distributions, diagnostics, run status and output schema version. Archive
  actual configuration and code changes needed for replay. Use separate run IDs.
- Aggregate monthly by run and month. Save individual snapshots only on schedule
  and selected agent histories on request. For other mobility lags keep compact
  prior class/rank vectors. Include boundaries and missing reasons. Keep detailed
  journal traces for small tests or explicit audit runs. Stream large output.
- Use CPU only. With bounded candidate samples, process batches proportional
  to agents × rounds × sample size plus firms and ownership links. Maintain
  available seller and vacancy pools without rescanning all firms per buyer.
  Sorting for ranks and the proposal lottery is O(N log N). Avoid N×N matrices and dense monthly histories.
  Measure before parallelizing on the 8 GiB target. No performance claim yet.

## Dependency policy

Conda owns Python and packages. Phase 1A uses Python 3.12, NumPy, Pydantic and pytest.
Add NumPy and validation tools at the first executable slice that needs them,
Ruff for code quality when introduced, SciPy only for needed numerical routines,
then a single analytics frame library, storage and UI packages as justified.
Update the manifest, exact Apple Silicon spec and tests together. Keep Python
3.12. No global setup, alternative environment manager or empty application shell.


## Configuration and completed runs

Frozen Pydantic models expose validation constraints and parameter metadata
for generated documentation and the future configuration page. Field metadata
includes section, category, symbol, units, mechanism, rule and implementation
status. Nested values are immutable tuples or models. Snapshot the complete
JSON before initialization and compute a stable content digest. The paired
builder accepts explicit treatment paths, verifies controls and retains a
common seed. Distinct fixed numeric randomness channels prevent changes in
draw counts from shifting unrelated mechanisms. The headless CLI writes a
completed JSON result or a failure record with month and stage. Inputs can be
previewed without running a market month.


## Local application boundary

The Streamlit entry point exposes ten pages. The scenario schema owns default
values and input domains. A draft and a separate confirmed JSON snapshot live in
session state. Only explicit execution actions invoke the scheduler. A run is
published as an immutable compressed JSON record using an atomic local link.
Each page reads recorded observations. The active run is retained in memory
by reference for display changes. Paired sweeps retain aggregates.

The research observer reads verified periods, accumulates household cash flows
and firm retained earnings and holding gains, then saves those totals at the
same boundaries as individual states. The observer has no behavioral feedback.
The mathematical explorer calls pure kernels also used by the engine. An
equation and variable catalog links the kernels, model symbols and parameter
paths. The social analytics use observed snapshot IDs and boundary values.


## Phase 2A freeze

Schema 2 migrates unversioned and version 1 scenarios by adding equal ownership
and leaving old settings intact. The shared-vector implementation preserves
the Phase 1B arithmetic order. Firm-specific rosters use sparse positive
entries grouped by firm with a cap of four million entries. One projection
function supplies valuation, payouts and retained profits. Digital records
store the full configuration snapshot, fingerprint and model version.

The model remains headless. The interface retains all ten pages. New ownership
metadata uses the same schema, the mathematical specification refers to the
same matrix projection, and the factorial output is available read-only in
Experiment Lab.
