# Roadmap

| Phase | Deliverable | Exit criterion |
|---|---|---|
| 0 · Model specification | Environment, contracts, methodological decisions and arithmetic fixtures prepared for review | Owner reviews open choices and authorizes Phase 1 |
| 1A · Minimal Economic Engine | Headless markets, classification, configurable firm profiles, retention, distribution and diagnostics | Accounting and replay pass, 1,000 × 10 run measured, stability report reviewed |
| 1B · Model Configuration Interface & Basic Analytics | Full-width local Streamlit configuration, scenario management and basic dashboard | Saved schemas round-trip, analytic controls stay separate, dashboard reads completed runs |
| 2A · Ownership and freeze | Fixed heterogeneous equity claims, separated opening interventions, application integration and 30-seed factorial | Uniform trajectories match Phase 1B, fixed-share books reconcile and v0.2.0 is archived |
| 2B or later · Conditional scope | Scope requires a separate decision | No ongoing economic expansion |
| 3 · Social mobility | Skills, education, shocks, barriers, histories, relative and absolute transitions | Verified longitudinal joins and channel ablations |
| 4 · Institutions and sectors | Funded fiscal policy, public education, necessities, discretionary goods and services | Treasury and sector accounts close, basket documented |
| 5 · Research interface | Extended research views, experiment comparisons, agent inspection and documentation | Every displayed value traces to a verified run or explicit missing status |
| 6 · Experiments and optimization | Paired replications, sensitivity, ablations, Parquet, DuckDB, benchmarks and possible calibration | Reproducible manifests, uncertainty summaries and measured resource use |

**Current gate.** The v0.2.0 economic model is frozen after Phase 2A.
Review the [verification and factorial results](../reports/PHASE_2A.md).
Preparation of a GitHub repository, deployment and academic work are separate tasks.

1. Validate scenario inputs, units and seed mapping. Build state and matched
   initialization. Check attained wealth Gini including claims.
2. Implement atomic settlement and independent stock reconciliation. Replay
   the worked month and error cases before introducing decisions.
3. Add continuous curves, employer planning, matching and funded payroll.
4. Add rationed shopping, surplus, dividends and the verified monthly close.
5. Add distributional and macro measures, classification, replay manifests and
   small multi-month integration tests. Review traces before scaling up.

Keep empirical calibration contingent on suitable data. Demography, inheritance,
credit and international trade require separate scope decisions.


## Completed Phase 1B scope

- Full-width configuration page with Economy, Population, Social Stratification,
  Behavioral Functions, Business, Labor and Goods, Social Mobility, Institutions
  and Numerical settings. Basic and Advanced views share the registry. Show
  deferred mechanisms as unavailable.
- Save, load, duplicate and compare scenarios, named presets, reset by field
  or all, JSON import/export, preflight validation and initialization preview.
  Start from an immutable full snapshot. Offer a controlled paired setup.
- Edit class counts, labels, thresholds and criterion with 3/5/6/10 presets.
  Plot and edit behavior anchors independently of classes.
- Show real and nominal GDP, unemployment, consumption, inflation, income/cash/
  book/adjusted Ginis, Lorenz, wealth distributions, group counts, firm sizes,
  HHI and account diagnostics from actual runs. Start with a completed-run
  workflow. Add interactive execution controls only with step-safe semantics.
