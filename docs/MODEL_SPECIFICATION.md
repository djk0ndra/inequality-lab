# Minimal distributional economy · v0.2.0

**Question.** If households start with different distributions of claims on the
same resources, how do spending, employment, output and subsequent wealth differ?
No equation uses aggregate inequality to determine growth, productivity or
unemployment. Results are conditional on the specified rules. See the Phase 1A verification report for measured runs.

## Boundary and state

One closed economy, one divisible storable final good, N working adults, F active
firms, one month per tick. All adults supply at most one worker-month and belong
to the labor force. Population, firm identities, capacity and ownership stay
fixed for this first experiment. A dormant treasury has no flows. Time t uses
the verified close of t−1 as opening state. All flows reset each month.

| Entity | Persistent traits and keys | Carried stocks and signals | Current flows and derived observations |
|---|---|---|---|
| Person i | immutable ID, efficiency h_i, reservation wage r_i, search propensity s_i, price sensitivity β_i, persistent preference offsets | cash m_i, previous employer or null, previous income, previous class for comparison | new employer, wage, demand budget, spending, dividend, saving, disposable income, book wealth, real measures, ranks, classes |
| Firm j | immutable ID, single sector, labor productivity A_j, physical monthly limit cap_j, wage multiplier v_j | cash f_j, goods n_j, last price, expected demand e_j, previous first requests, hires and vacancies | offers, matches, effective labor, potential output, production, sales, revenue, payroll, surplus, dividend, closing equity and revenue share |
| Claims | household and firm IDs | fractions a_ij | distributions and changes in carrying value |
| Economy | configuration, seed, base price and reference thresholds | month, previous CPI, total endowed cash, stream state | diagnostics, aggregates, residuals, run metadata |

Class and wealth are derived at a named boundary. Recompute from primary stocks.
Age, education spending, risk preferences, entrepreneurship, installed capital,
firm age and fiscal policy acquire state only when their mechanisms are added.
Store sparse histories separately. [Accounts](ACCOUNTING.md) defines the ledger,
valuation and identities. [Parameters](PARAMETERS.md) gives units and defaults.

## Opening experiment

1. Allocate M between firm cash φM, proportional to drawn firm liquidity
   weights, and household cash (1−φ)M. Start with zero inventory. Construct a
   fixed matrix A. The control gives every household 1/N of every firm. A common
   owner vector needs only N entries. Generated alternative portfolios use equal,
   rank-power, lognormal or Pareto weights over an eligible pool. Each firm's
   roster may be sampled separately. Explicit custom triples give fixed ID
   assignments. Every column has positive total weight and a unit share sum.
   Skill and preference streams remain independent of cash and ownership.
2. For a distribution experiment fix one vector of positive base weights x.
   Supported designs should include uniform, gamma, lognormal, Pareto and mixtures.
   For a joined tail draw below threshold u from a lognormal truncated at u
   with probability 1−τ, otherwise draw u(1−U)^(−1/a) with U uniform on [0,1).
   This specifies tail mass independently and allows a density break at u.
3. For M > 0 set m_i = (1−φ)M softmax_i(λ log x). Subtract the maximum log weight
   before exponentiating. Compute b_i including equity, then the achieved Gini.
   With common equal claims this curve is nondecreasing for λ ≥ 0. Its supremum
   for a unique maximum is (1−φ)(N−1)/N. With k tied maxima replace (N−1)
   by (N−k). Equal equity adds the same amount to every observation, leaving
   pairwise differences unchanged while scaling the cash Gini by 1−φ.
   If M = 0 allow only an untargeted stress test with missing Gini. For φ = 1
   common claims allow only equality. Test λ = 0 first. Reject unreachable
   targets, double the upper bracket until enclosed or the search limit, then
   bisect. Treat bracket exhaustion as a reported calibration failure. Return only a solution within tolerance.
   Store λ, target, attained cash and wealth Ginis, tail shares and residuals.
   Tilting changes the original marginal law. Label the resulting distribution.
   For unequal claims compute book wealth with the realized claim values A E.
   Bound its Gini using the triangle inequality for pairwise differences.
   Scan a deterministic exponent grid and bisect within a sign-changing
   interval. An unsuccessful grid is evidence for the specified design range.
   A separate cash-only target calibrates the money distribution independent
   of claims. Economic outcomes never use scenario target values.
4. Pair 0.20, 0.45 and 0.75 using the same ranks, skills, institutions, initial
   total wealth, firm resources and random keys. At N=1000 and φ=0.10 the
   upper bound is 0.8991 for a unique maximum. An equal treatment uses λ=0.
   Vary ownership separately. One Gini can describe many different tails.
5. Initialize e_j = target_utilization × cap_j, price p0, zero prior vacancies
   and neutral demand pressure. Skip first price and expectation updates.
   Previous income and growth are missing until observed. Use opening wealth as
   the default behavioral signal. Income-based variants require a documented
   common initialization or a preperiod and a separate baseline measurement.

## Monthly transition

The sequence below is binding for the baseline. All decisions within a stage
read the same input snapshot. Positive part [x]+ = max(0,x). Clamp confines a
value to the specified interval. Index j is implicit in firm equations.

### 1. Expectations, price and payroll envelope

Apply only scheduled exogenous switches known at opening. Let z be last month's
first-choice demand in units, including unmet requests counted once. Repeated
attempts are excluded. Smooth e ← (1−ρ)e + ρz. Target end stock n* = νe.
Use the previous posted price p_old and opening stock n0.

~~~text
pressure = clamp((e + n* − n0 − cap) / cap, −1, 1)
p = clamp(p_old exp(κ pressure + ξ log(cost_target / p_old)), p_min, p_max)
cost_target = (1 + markup) wage_base v / A
q_plan = min(cap, [e + n* − n0]+)
tightness = last_unfilled / max(1, last_posted)
offer_ij = wage_base v_j (1 + γ tightness_j) h_i
w_max = wage_base v (1 + γ tightness) h_max
slots = min(N, ceil(q_plan / (A h_mean)), floor(f0 / w_max))
~~~

h_mean is the population mean efficiency. Set slots to zero if expected unit
revenue pA falls below wage_base v (1 + γ tightness). The conservative
maximum-wage envelope can leave liquidity idle. Report binding constraints.
Competition enters through buyers' choices and lagged requests. Prices remain
fixed through settlement. A high posted price need never clear the market.

### 2. Labor search and production

One-month contracts are reviewed simultaneously. In the retention variant
incumbents who draw a voluntary search leave their contract before applying.
Other incumbents seek renewal with the retention probability. Require a funded
slot and an offer meeting the reservation wage. If renewals exceed slots,
use the same uniform lottery rule as vacancies. Displaced incumbents can
search this month. Report economic layoffs (eligible renewals rejected by the
slot cap), voluntary attempts and separations. With retention zero, all
contracts expire and the original rematching rule applies. Each unplaced
person searches with probability s_i, with voluntary attempts also eligible.
In each of R_L rounds an unmatched searcher samples up to k_L distinct firms
with remaining slots uniformly, accepts the highest offer meeting r_i and
applies there only. Break equal offers using keyed draws. Firms draw uniformly
without replacement up to their remaining vacancies. Commit simultaneously.
Repeat for rejected or unmatched applicants. Record worker IDs, failed searches
and vacancies. There is no double employment. Rematching may exaggerate turnover.
A retention variant must be compared before interpreting mobility.

~~~text
L_eff = Σ matched h_i                 q_potential = min(cap, A L_eff)
q = min(q_plan, q_potential)          payroll = Σ matched offer_ij
~~~

Pay contracted wages in full even if capacity binds. Debit opening firm cash,
credit each worker, add q to stock. Record potential, planned and actual output
separately. No receipt from this month's sales may fund this payroll. Unemployment
is one minus the fraction matched. Nonsearchers stay in its denominator by design.

### 3. Household budgets and continuous behavior

Let x_i be one of four opening signals. The default is the midrank of book
wealth in [0,1]. Real book wealth is nonnegative base CU/person. Lagged real
disposable income is nonnegative base CU/person/month and uses the last closing
CPI. Resilience is opening cash divided by the previous posted price index in
CU per good times the positive reference essentials basket in goods/month.
Its unit is months. Use p0 initially. For each signal, use strictly increasing
finite anchors in its domain and constant endpoint extrapolation. On [x_l,x_(l+1)] use

~~~text
f_k(x) = y_kl + (y_k(l+1) − y_kl) (x − x_l)/(x_(l+1) − x_l)
θ_ik = clamp((enabled_k ? f_k(x_i) : constant_k) + ε_ik, low_k, high_k)
~~~

Draw ε once per person and channel. Keep it across months and paired scenarios.
Clamping changes the realized mean, so report it. Flat anchors remove the rank
effect. Later monotone cubic interpolation must preserve bounds. Analytical classes never enter behavior or matching. Finite-sample ranks
may still move in steps. Real wealth levels are a sensitivity alternative.

For wage income y_i just received and opening cash m_i, use

~~~text
available = m_i + y_i
reserve = buffer_units × previous basket price
desired = max(needs_units × previous basket price,
              θ_consume(i) × y_i + draw_rate × [m_i − reserve]+)
budget = min(available, desired)
~~~

Use p0 initially. The reserve slows discretionary drawdown and is a soft target.
Here θ_consume(i) is the consumption channel coefficient.
The timing variant earmarks current wages until shopping ends. Its budget
uses opening cash with last month's wage as newly spendable income, initially
zero. Subtract that wage from the stock eligible for discretionary drawdown.
Wages settle before shopping in both variants. Current dividends arrive after shopping. Prior dividends are already in opening
cash. Actual spending may be below budget. Saving is the residual after actual
spending. There is no independent saving share. No automatic return on cash.
Any later education or subscription order competes for the same funded balance.

### 4. Goods matching

Each buyer with a positive budget samples up to k_G distinct sellers uniformly.
Choose one with probability proportional to (p_j/p0)^(−β_i), using stable log
weights. This first inquiry can reach a stocked-out seller. Record z_j as the
sum of first requested budgets divided by p_j, including failed inquiries.
For every seller batch, requested units d_ij equal remaining budget / p_j.
Allocate d_ij × min(1, available_stock_j / Σ_i d_ij) if demand is positive.
Settle both cash legs and goods together. In later rounds sample only sellers
with stock and exclude exhausted offers. Stop after R_G rounds or exhaustion.
Keep unspent cash. Report unmet budgets, stockouts and repeat attempts separately.
This permits simultaneous shortages and unsold stock without an equilibrium solver.

### 5. Distribution, close and measurement

Compute revenue, operating surplus π and repricing separately. For post-sale
cash f*, reserve floor B and payout share d, distribute

~~~text
D_j = min(d × min([π_j]+, [revenue_j − payroll_j]+), [f*_j − B_j]+)
dividend_i = Σ_j a_ij D_j
income_i = disposable_i = wage_i + dividend_i
saving_i = disposable_i − actual_spending_i
~~~

Pay owners, close stocks, value equity, classify, compute diagnostics, verify
invariants, then persist and advance. No new firms, fiscal payments, education
or investment stages run here. Turning payouts off retains funds and may change
future hiring. Record this mechanism when interpreting interventions.

### Timing of later extensions

At opening apply preannounced policy. Withhold wage taxes at payroll and fund
pre-shopping transfers only from available treasury cash. Reserve public orders
before promising benefits. Include funded equipment and public buyers in the
goods allocation with separate use codes. Pay profit tax after computing surplus
and withhold dividend tax at distribution. Late receipts can fund next month's
benefits. Education needs a funded provider and lagged skill updates. Settle
subscriptions and exits after incumbent dividends so new shares participate
from the next month. Reconcile installation, depreciation and claims before
measurement. Each extension needs its own reviewed budget and rationing rules.

## Measurement contract

- **Prices and volume.** Fix a basket of 1/F units per original seller.
  CPI_t = (Σ p_jt/F)/p0, base 1. This measures posted offers including unavailable
  goods. Publish stock coverage and the traded unit value separately (missing
  without sales). Deflate flows and closing stocks by CPI_t. Inflation and real
  GDP growth are consecutive ratios minus one, missing without a positive prior
  observation. Real GDP uses p0 times physical output. Productivity is output
  per employed worker-month. Report nominal and real wages among workers.
- **Distribution.** For sorted nonnegative values b_(i), one-based i, use
  G = Σ(2i−N−1)b_(i)/(N Σb). Include zeros. With zero total, G and shares
  are undefined with a reason. Reject negative inputs under this convention.
  Lorenz points are cumulative population and value shares including the origin.
  Fractionally split boundary mass for top and bottom shares. Use empirical
  inverse-CDF quantiles, and the midpoint of the two central values for an even
  sample median. Flag a zero P10 or Palma denominator. In later Theil T use
  0 log 0 = 0. Atkinson needs a declared aversion and zero-income convention.
- **Social position.** Publish separate relative and absolute labels. For ties
  use (count below + half count equal)/N, with right-open bins and final endpoint
  included. Ties stay together even if class sizes miss targets. Absolute cutoffs
  stay fixed in base purchasing power. Use real book wealth by default. Income,
  disposable income and months of essential expenses require their own cutoffs.
  Resilience = cash / price of a declared positive monthly essentials basket.
  Disable a composite until weights, fixed reference scaling and missing rules
  are specified. Never silently reuse wealth thresholds for another measure.
- **Mobility.** Join stable IDs at t and t+h. Count origins by row and destinations
  by column. Divide by origin totals, mask empty rows. Sum above/below diagonal
  for unconditional upward/downward rates using counts divided by matched N.
  Report persistence, real changes, quintiles, deciles and Pearson correlation
  of midranks (missing for constant ranks). Separate rank reshuffling from real
  gains. Full longitudinal analysis belongs to Phase 3.
- **Competition.** For positive sector sales use revenue shares, HHI = Σ share²
  on [1/F,1] for F sellers, CR4 = sum of up to four largest. Report ownership
  concentration separately using within-firm fractions. Missing totals stay missing.

All proposed behavior is a transparent experimental hypothesis. See
[Assumptions](ASSUMPTIONS.md) for alternatives and [Validation](VALIDATION.md)
for rejection criteria. There are no calibrated elasticities or forecast claims.


## Firm profiles and stability diagnostics

Independently draw each firm attribute from its configured constant, uniform
or multiplicative lognormal profile. Capacity multipliers scale N/F. Initial
liquidity weights divide the fixed opening firm cash envelope. Fixed size
labels use employee counts and editable measurement thresholds only.
Record desired slots foregone to liquidity, price viability failures, cash held
by firms without a contract, unused physical capacity, closing stocks, unfilled
funded budgets, separations and hires, bound prices, consecutive no-trade
months and months with neither output, employment nor sales. Keep inactivity
in reported samples.

Compute three parallel household distributions at each observation. Cash is
liquid balances. Book wealth includes pro rata book equity. Adjusted book
wealth replaces inventory value by the configured fraction of the lower of
the current quote and p0 times physical stock. The adjustment changes only
that measurement series. Use book wealth for the wealth behavior signal.

Analytical class counts, labels, criteria and cutoffs change only observations.
Use sorted cutoffs, an equal number of absolute boundaries, and one label per
resulting group. Presets for 3, 5, 6 and 10 groups are provided. Arbitrary
valid counts and labels are permitted. Test trajectory invariance under
replacement of the entire classification and size configuration.


## Identification of ownership in Phase 2A

Let e = A E at opening. For a generated matrix, targeting Spearman dependence
permutes portfolio rows with common cash draws held fixed. Sorted and reverse
sorted ranks give the attainable extreme correlations for the realized margins
including ties. The implementation bisects a reproducible noisy rank ordering,
checks the declared tolerance and verifies the realized cash and claim values
after tilting. A discrete target may not be attained by this path. For an
explicit custom matrix verify the relation with IDs fixed.

Four interventions hold either the ownership columns, liquid cash, the
marginal distributions of both cash and claims, or every individual's initial
book wealth fixed. In the last case construct cash as b_i* − e_i, verify
nonnegative balances and reconcile aggregate cash. This preserves book wealth
at the opening boundary. The economic transition remains free to diverge.

The factor pilot compares cash Ginis .20/.70, equal/concentrated ownership and
flat/declining spending curves. Retention, finance, money, technology and other
controls stay fixed. See [Phase 2A results](../reports/PHASE_2A.md).
