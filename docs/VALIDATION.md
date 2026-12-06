# Verification and validation plan

## What is executable now

Run `conda run -n inequality-lab python -m pytest -q` in the project root.
[Specification tests](../tests/test_specification.py) check the documented
matrices, hand accounts, edge cases and calibration bound. These independent
arithmetic examples remain independent acceptance fixtures. Phase 1A adds
unit and integration tests and measured runs. Empirical validation is deferred.

## Acceptance gates for the engine

Use fixed small fixtures first, then randomized 100–1,000 person runs. For each
check retain expected values independently of production helpers. Apply the
[declared tolerance](PARAMETERS.md) to continuous quantities. Fail immediately
on invalid IDs, overdrawn accounts, duplicate postings, negative stock, nonfinite
inputs or a broken identity. Distinguish a missing metric with reason from failure.

| Gate | Construction and expected result |
|---|---|
| Cash and atomicity | After every batch reconcile individual debits and credits, after every month compare all cash to opening M. Duplicate, negative, NaN and competing overdraft orders fail before either leg moves. |
| Ownership | Each active column sums to one. A 3:1 split of 8 pays 6 and 2. No payout changes consolidated wealth on its own. Reject ownerless firms and unfunded dividends. |
| Inventory | Opening + production − sales = close per firm. Two equal funded requests for the last unit each receive half. Unfilled cash stays with buyers. Empty demand has no division. |
| Accounts | Reproduce the worked month in [Accounts](ACCOUNTING.md). Reprice idle inventory with zero GDP. Sell only old stock with zero GDP. Store all output with positive GDP and zero revenue. Compare production, expenditure and income from separate records. |
| Labor | One contract per ID. No money means no hiring. Reject offers below reservation. Verify capacity, payroll envelope, unemployment and absence of future sales in hiring. |
| Budgets | With zero funds even a positive need cannot spend. Test reserve binding, zero draw, full draw, zero income, unmet demand and next-month dividend availability. |
| Curves | Exact anchors, midpoint, endpoints, clamping and continuity around each cut. Reject repeated x. Preserve individual offsets across ticks. A disabled slope must ignore rank. |
| Distribution | Equal positive values give G=0. A sole holder gives (N−1)/N. [0,1,3] gives 0.5. All zero is missing. Check Lorenz endpoints, zero P10, tied top shares and invalid negatives. |
| Initialization | Match targets on total wealth within tolerance. Preserve money, total claims, ranks and common draws. Reject infeasible high targets, identical weights for a positive target, and overflow. |
| Classification | Fixed real thresholds survive nominal rescaling. Ties stay together. Everyone can move above an absolute line. Identical real states may change rank if peers change. |
| Mobility | Origins [0,0,1], destinations [1,0,1] give rows [0.5,0.5], [0,1], upward 1/3. Mask empty origins. Check survival of joins after row permutations, constant rank and real gains without rank movement. |
| Macro and concentration | Doubling all prices at constant quantities doubles nominal GDP only. Check basket inflation, no-sales flag and zero prior GDP. Equal four sellers give HHI .25 and CR4 1, monopoly gives 1, no sales is missing. |
| Replay | Same config, builds and seed reproduce states, including checkpoint restart. Permute rows, vary snapshot frequency and disable unrelated draws. Compare by ID and distinguish tolerance from bitwise replay. |
| Scheduling | Perturb future policy and require identical earlier states. Compare shuffled submissions, batched rationing, partial contract renewal and delayed disposable receipts. Log timing sensitivity. |
| Failure | Inject an invalid final posting, verify rollback of stocks and streams, no published bad month, then replay successfully from last checkpoint. |

## Extensions and stress cases

- Phase 2 must test funded issuance, dilution, secondary transfers, failed entry,
  mutually exclusive final uses, installation lag, depreciation without payment,
  exit proceeds and exceptional losses. Turn off investment, scale effects and
  entry independently. With zero investment installed stock decays if δ > 0.
- Phase 3 must test education payment against a provider, skill lag, switching
  education off, no individual shocks, persistent preferences and transition
  matrices at multiple horizons. No fabricated agent history between snapshots.
- Phase 4 must test zero taxes, progressive bracket edges, tax settlement once,
  transfer rationing, an empty treasury, public purchase versus transfer,
  sector balances, basket substitution bias and treatment of unavailable goods.
- Across phases run equal and extreme feasible wealth, identical behavior and
  skills, zero payouts, no policy, no trade, one firm, a single person, zero M,
  full stockout and prolonged inactivity. Disabled future mechanisms are design
  restrictions until implemented. Test their switches when they exist.
- Benchmark 1,000 and 10,000 people, then 100,000 only within measured resources.
  Record hardware, builds, seed, horizon, firms, ownership density, snapshot
  cadence, repetitions, warm-up, wall time, peak resident memory and output size.
  Benchmark headless compute and storage separately. Bound worker count using
  measured peak memory with room for macOS. Never infer a benchmark from estimates.

## Scientific validation

Inspect time paths of inventories, blocked payroll, unmet demand, turnover,
price bounds, wealth tails and inactive runs. Follow the paired designs and cycle
diagnostics in [Assumptions](ASSUMPTIONS.md). Report uncertainty over independent
seeds and sensitivity to initialization, tails, timing, valuation and thresholds.
Predeclare windows and outcomes. A surprising growth sign is not a test failure.

For later empirical work specify geography, dates, unit of observation, survey
weights, price base, treatment of debt and omitted sectors. Separate calibration
moments from held-out targets, compare distributions and mobility over matched
horizons, record provenance and uncertainty, and document falsifying discrepancies.
Until then restrict claims to conditional computational experiments.


## Independent review additions

- Change labels, group counts, absolute cutoffs, classification criterion and
  firm size thresholds together. Require exactly equal economic paths.
- Compare renewals with monthly rematching. Verify funding, slot caps,
  reservation wages, one worker per contract, layoffs and voluntary search.
- Verify every opening firm profile is deterministic and independent of cash
  wealth calibration. Vary each behavior argument and test endpoints and lag.
- Change the inventory adjustment factor. Require identical books, cash and GDP.
- Preserve inactive and zero-trade runs. Compare initial firm cash, initial
  forecast, common initial price and wage availability timing under paired seeds.
- Measure wall time and peak process RSS using the named ARM64 environment.


## Phase 1B verification

The application tests isolate the local record directory, verify draft/confirmed
state separation and render pages against recorded scenarios including
zero-trade output. Economic regression compares the current headless result
with the archived Phase 1A command in a clean Python process. Browser checks
exercise the complete confirm, run, view and compare path. See the
[review report](../reports/PHASE_1B.md) for results and resource use.


## Phase 2A freeze

Test custom and generated columns, separate wealth and dividends, fixed claims
over time, zero finance, nonnegative residual cash, rank feasibility and
the distinction between firm and household concentration. Verify the default
trajectory against the preserved Phase 1B source in a fresh process. Retain a
fully enumerated factorial record per seed. Validate each contrast with
a known synthetic factorial response. Confirm the released build in a browser.
