# Phase 2A · Fixed ownership and model freeze

**Version v0.2.0.** The [Phase 1B archive](../reference/phase1b.zip) preserves
the complete pre-extension source, all 53 tests, exact environment, documents,
and saved control run and experiment. Every archived file is hashed. The
repository had an unborn main branch before this work. The release is a local
reproducibility archive and preparation for GitHub is a separate task.

## Economic changes

Let A be the fixed N × F matrix of ownership rights. Each firm column is
nonnegative and sums to one. With existing book value E_j = cash_j + p_j n_j,
household claims equal A E, dividend receipts equal A D, total income equals
wages plus dividends, and household book wealth equals cash plus A E.
The existing money, inventory, price, production and payroll rules remain in
force. Alternate inventory values change only adjusted observations. The
group wealth bridge uses fixed opening membership, reconciles household cash
flows and shows the composition of the change in the value of shares.

A common vector represents identical firm portfolios. Sparse entries allow
individual rosters and share mixes. The generated families use equal,
rank-power, lognormal or Pareto weights. A roster may be sampled from a
specified population pool. Custom triples preserve their household and firm
IDs. Actual population coverage, owners per firm, each firm HHI and the
separate inequality of aggregate claim values are reported.

Initial cash and claim dependence uses Spearman ranks. Rearrangement gives
the limits for the realized margins, including ties. A reproducible rank
alignment then searches for a permutation within tolerance and verifies the
achieved coefficient after monetary calibration. Combining an arbitrary book
Gini with fixed uneven claims uses a deterministic grid over cash tilt with
bracketed refinement. This conditional search can reject designs with no
attained solution on its path. An exact individual wealth intervention sets
cash to the difference between target wealth and claim value. It is feasible
only with nonnegative balances and a reconciled cash envelope.

## Controls and migration

| Contrast | Treatment | Preserved opening controls |
|---|---|---|
| Liquid concentration | Cash Gini .20 vs .70 | Matrix A, resources, firm liquidity, skill and choice streams |
| Ownership | Equal vs rank-power shares | Exact household cash vector and firm balance sheets |
| Dependence | Spearman target −.50 vs +.50 | Cash vector, each firm's shares up to row permutation, claim-value marginal distribution |
| Wealth composition | Equal vs mild rank-power allocation | Every household's opening book wealth, firm liquidity and ecosystem resources |

For the composition demonstration, the common firm cash share is 5%. Equal
starting book wealth of 100 CU per household is reachable under both arms.
Cash changes by household as the claims change. Preview reports the actual
outcomes and a reason for rejected targets. Schema 2 reads unversioned or
version-1 JSON with equal ownership. Stored runs remain immutable.

## Factorial pilot

Thirty independent NumPy seed streams, each used across all eight arms.
Each run contains 1,000 households, 10 firms and 36 verified monthly steps.
Money, firm resources and policy, initial skill and individual propensity
draws remain controlled. Both household cash distributions are calibrated
independently of claims. The high-ownership treatment jointly narrows the
pool to 25% and uses rank-power exponent 1.4. It does not hold the book Gini
fixed. With low cash concentration, the mean realized opening book Gini was
.1800 under equal ownership and .2576 with concentration. At high cash
concentration it was .6300 and .7010 respectively.

The consumption treatment varies a flat .80 curve against a line from .98 to
.62 over opening book-wealth rank. The seven outcomes are cumulative real
GDP, cumulative consumption deflated by monthly CPI, mean employment over the
36-month window, final median real book wealth, and final Ginis for income,
cash and book wealth. The signs below mean high cash concentration,
concentrated ownership and a declining curve respectively.

Each factorial contrast is twice the mean of the eight signed outcomes for
one seed, using products of factor signs for interactions. The reported mean
is over the 30 paired contrasts. MCSE is their sample standard deviation
divided by √30. The approximate 95% intervals are mean ± 1.96 MCSE and reflect
only Monte Carlo uncertainty under these rules.

| Outcome | Cash concentration | Ownership concentration | Declining consumption curve |
|---|---:|---:|---:|
| Cumulative real GDP, base CU | +482.09 ± 33.47 | +105.14 ± 20.45 | −6.08 ± 66.44 |
| Cumulative real consumption, base CU | +482.25 ± 32.86 | +107.43 ± 19.77 | −0.61 ± 65.16 |
| Mean employment, people | +1.103 ± .083 | +.253 ± .057 | −.008 ± .160 |
| Final median real book wealth, base CU | −26.658 ± .072 | −24.518 ± .082 | −.951 ± .054 |
| Final income Gini | +.00002 ± .00026 | +.01130 ± .00047 | +.00136 ± .00053 |
| Final cash Gini | +.27965 ± .00011 | +.03000 ± .00023 | +.09410 ± .00013 |
| Final book Gini | +.21111 ± .00009 | +.22751 ± .00033 | +.07266 ± .00011 |

Cells show estimate ± one MCSE.

| Real GDP interaction | Estimate | MCSE | Approximate 95% interval |
|---|---:|---:|---:|
| Cash × ownership | +96.37 | 15.92 | [+65.16, +127.58] |
| Cash × curve | +434.55 | 25.51 | [+384.55, +484.55] |
| Ownership × curve | +87.65 | 21.07 | [+46.36, +128.95] |
| Cash × ownership × curve | +62.17 | 22.23 | [+18.60, +105.75] |

Average cumulative real GDP was roughly 207,000 base CU by arm. The main cash
effect is about 0.23% of that scale. The curve's GDP main effect is near zero
while its interaction with cash concentration is larger. These diagnostics
are conditional on the model, initial treatment levels and time window. The
uncertainty intervals provide no empirical validation. The
[full machine-readable results](phase2a-factorial.json) record every setup,
opening distribution, status, verified periods count, inactivity summaries
and all 49 contrasts. All 240 runs completed. No no-trade or inactive
months occurred in this grid. A separate zero-firm-cash stress case still
records the inactive outcome.

## Verification and performance

All 70 tests pass, including the original 53 cases and 17 new ownership regressions.
Uniform-ownership standard period and snapshot results exactly match the
Phase 1B archive under the current environment. Coverage includes sparse
columns, custom payees, preservation of the monetary envelope, the cross-sector
book reconciliation, rank feasibility, fixed wealth, migration, factorial
contrasts and the shared ownership equation explorer. In the browser,
a preset with a 25% owner pool yielded 75% of households without claims.
The run completed and displayed dividends, ownership concentration and
the fixed-share probe. The full factorial report rendered in the light UI.

Measured on Apple M2 with 8 GiB and Python 3.12.16. Times include verified
research observations and in-memory snapshots. They exclude browser
rendering and disk persistence. Medians and maximum peak process RSS are
from three independent processes. The full factorial run took 20.14 s.

| Configuration | Time | Peak RSS |
|---|---:|---:|
| 1,000 × 10 × 36, shared equal ownership | 0.177 s | 50.1 MiB |
| 1,000 × 10 × 36, sparse ownership, 823 entries | 0.249 s | 50.1 MiB |
| 10,000 × 100 × 36, sparse ownership, 7,874 entries | 0.674 s | 97.5 MiB |

~~~sh
PYTHONPATH=src conda run --no-capture-output -n inequality-lab python benchmarks/phase2a.py --output phase2a-repeat.json
PYTHONPATH=src conda run --no-capture-output -n inequality-lab python benchmarks/phase2a_sparse.py
~~~

## Frozen boundary

Rights are book claims on net assets and distributions. The model excludes
physical capital accumulation, equity trading, issuance, market
capitalization, firm entry and exit, banks, debt and credit, fiscal or monetary
policy, international trade, demography and inheritance. Individual histories
depend on saved snapshots. Phase 2B requires separate authorization.
