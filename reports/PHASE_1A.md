# Phase 1A verification and first simulations

The headless engine reached the review gate. The [roadmap](../docs/ROADMAP.md)
places the Streamlit configuration page and dashboards in Phase 1B.

## Implemented

- Frozen typed configuration with schema-derived parameter reference, stable
  JSON snapshots and digests, opening preview, explicit treatment paths for
  paired experiments and parameter differences.
- Fixed-money initialization, five cash weight families including the joined
  tail, numerical Gini calibration, independent worker and firm draws and
  explicit equal firm claims. Eight types of firm attributes can be varied
  across firms, with separate price pressure and cost coefficients.
- Bounded labor and goods matching, payroll funding, production and inventory,
  posted prices, proportional rationing, operating surplus and funded dividends.
  Labor supports monthly rematching, retention, voluntary search and layoffs.
- Four independent consumption signals, persistent deviations, absolute and
  relative classifications with arbitrary valid group counts, and parallel
  cash, book and adjusted book measurements. The headless result keeps data for
  Lorenz curves, distributions, class counts, firm sizes and HHI.
- Verification at each month boundary with both sides of all cash flows, physical
  goods, inventory valuation, equity, consolidated wealth and three nominal
  GDP calculations. An invalid period leaves earlier observations available.
  Inactivity, shortages, hiring constraints and stock accumulation are reported.

## Verification

34 pytest checks passed. Tests include the independent worked transaction case,
capital gain exclusion from GDP, zero-cash cases, Gini feasibility, exact replay,
atomic rejection of invalid postings, the class and firm-size invariance across
every month, valuation independence, all four behavioral arguments, funded
retention, timing and partial result retention after an injected failure.
A separate stress pass completed 90 varied small configurations over 16 months.

All 60 planned sensitivity runs reached month 36 with verified accounts.
The largest absolute cash residual was 4.37e−11 CU against 100,000 CU available.
The largest absolute goods residual was 1.42e−14 goods. The largest GDP
reconciliation residual across expenditure and income was 3.64e−12 CU.
The machine-readable [sweep results](phase1a-results.json) preserve each arm,
seed, complete configuration, maximum residuals and inactivity outcomes.

## Seed 42, 1,000 people, 10 firms, 36 months

| Opening target for book Gini | Achieved opening book Gini | Closing cash Gini | Closing book Gini | Closing adjusted book Gini |
|---:|---:|---:|---:|---:|
| .20 | .20006 | .13440 | .10355 | .10393 |
| .45 | .44990 | .28756 | .22147 | .22230 |
| .75 | .74999 | .48383 | .37132 | .37273 |

In the middle arm the final month had nominal GDP 5,067.23 CU, real GDP
5,536.25 base CU, unemployment 53.1%, monthly inflation −0.0171%,
income Gini .54986 and sales HHI .10202. Total real GDP over 36 months was
206,366.01 base CU. The three arms reallocate initial cash with firm liquidity,
claims, resources, institutions and random channels held constant.

## Sensitivity and instability

Changes are medians and min–max ranges of differences in **cumulative physical
output** versus a paired baseline, seeds 42–45. A common quantity comparison is
necessary when the initial price also determines the deflator base. Base
behavior uses flat rank anchors, with persistent individual offsets and a cash
drawdown rule. Baseline mean unemployment across months has a median of 51.5%.

| Treatment | Median output change | Seed range | Median mean unemployment | Months without trade per seed |
|---|---:|---:|---:|---:|
| Opening book Gini .20 | −0.05% | −0.23% to +0.12% | 51.4% | 0 |
| Opening book Gini .75 | +0.16% | −0.02% to +0.39% | 51.3% | 0 |
| Retention .95 and voluntary search .05 | −0.04% | −0.73% to +0.20% | 51.5% | 0 |
| Firms receive 5% of initial cash | +3.74% | +3.52% to +4.05% | 49.7% | 0 |
| Firms receive 20% of initial cash | −9.84% | −9.98% to −9.80% | 56.2% | 0 |
| Firms receive no initial cash | −100% | −100% to −100% | 100.0% | 36 |
| Initial forecast at 25% of capacity | −1.54% | −1.91% to −1.45% | 52.2% | 0 |
| Initial forecast at 95% of capacity | −0.58% | −0.70% to −0.42% | 51.7% | 0 |
| Zero initial forecast | −12.77% | −12.97% to −12.54% | 57.6% | 1 |
| Initial price 8 CU | −24.20% | −24.47% to −23.89% | 63.2% | 9 |
| Initial price 16 CU | −15.29% | −15.40% to −15.02% | 58.8% | 0 |
| Defer spendability of wages | −16.98% | −17.17% to −16.65% | 59.6% | 0 |
| Fixed posted prices | −23.47% | −23.53% to −23.13% | 62.7% | 0 |
| Heterogeneous firm profiles | −8.36% | −19.00% to −4.04% | 57.0% | 0 |

The retention arm reduced average monthly turnover from a median of 95.2% to
14.6%. Turnover is the fraction of previously employed people who leave or change
employers, excluding the first month when there are no incumbents. The measured
output differences in the Gini treatments changed sign across seeds. Four seeds
describe an initial sensitivity check.

Under zero firm funding, households retain cash but firms cannot pay the first
payroll. With no output, sales cannot replenish firm cash. All four paths remain
inactive for the entire window. A zero forecast permits orders against firms
without stock. These requests produce a recovery path after the first month.
A price of 8 starts below unit wage cost. The viability rule prevents hiring until
the posted price adjusts. These are consequences of the documented rules.
Starting with 5% firm liquidity blocks more payroll slots but leaves more initial
cash available to households. The 5% versus 20% comparison jointly moves both
sides of the cash envelope. It also changes the cash concentration needed to
reach the same book Gini. Treat it as a joint initial condition sensitivity.

## Performance on Apple M2, macOS 14.6, 8 GiB

Python 3.12.16 ARM64, NumPy 2.5.4, Pydantic 2.14.3, seed 42. Fresh processes
each include initialization, verification, metrics and conversion of retained
snapshots to in-memory lists. Wall time excludes imports and JSON serialization.
Peak RSS includes the interpreter, imports and in-memory snapshots. The cadence
is twelve months plus opening and final snapshots. Three-trial rows report
median wall time and the largest process peak RSS. The last two rows are
single runs.

| People × firms × months | Trials | Wall time | Peak RSS |
|---|---:|---:|---:|
| 1,000 × 10 × 36 | 3 | 0.126 s | 50.9 MiB |
| 10,000 × 100 × 36 | 3 | 0.571 s | 84.8 MiB |
| 10,000 × 100 × 360 | 1 | 5.222 s | 170.6 MiB |
| 100,000 × 100 × 36 | 1 | 5.364 s | 241.1 MiB |

Reproduce the sweep and benchmark into a new file from the project root.

~~~sh
PYTHONPATH=src conda run -n inequality-lab python benchmarks/phase1a.py --output phase1a-repeat.json
~~~

## Limits and decisions for review

- The price viability threshold, conservative maximum-wage payroll envelope and
  initial credit restriction influence recoveries. Compare vacancy-level funded
  wages, wage and price lags, and retention over longer horizons. Check whether
  oscillatory paths survive less synchronized decisions.
- Equal ownership is fixed across every firm. Heterogeneous firms use independent
  parametric opening profiles. Entry, exit, capital accumulation and equity
  trading are Phase 2. Ownership concentration requires a separately identified
  treatment with clear control of liquidity and equity.
- The budget curve is unidimensional and defaults to a flat rank relation.
  Before comparing mechanisms, predeclare an outcome and test rising and falling
  anchor curves, different tails and liquid versus total wealth signals. Results
  remain conditional on those rules.
- Posted prices can overvalue unsold stock and the fixed basket includes
  unavailable products. Adjusted wealth is a sensitivity series. Stock age is
  absent. Compare alternative valuation fractions and absolute class thresholds.
- Full longitudinal mobility, policy instruments and empirical calibration are
  deferred. Class and firm sizes here are analytical. The headless workflow
  records completed runs and preceding verified periods after a failure.
  Interactive pause, resume and cancellation require a later reviewed interface
  and persistence design.
