# Parameters

The typed [scenario schema](../src/inequality_lab/config.py) owns defaults,
validation and parameter metadata. The [generated registry](PARAMETER_REFERENCE.md)
lists paths, mathematical notation, economic meaning, units, ranges, defaults,
mechanisms, rules and status. Section and mode metadata describe how the planned
configuration page can expose each setting. Institutional and mobility controls
with deferred status are absent from the executable configuration.

A tick represents one month. CU is nominal currency. Real wealth and income
use the fixed basket price index. A firm reserve uses nominal CU. Initial
capacity multipliers are scaled by population divided by firm count.
Rates apply per month.

## Validation across fields

- Base price must lie between the posted price bounds. Price levels used for
  comparing output across scenarios must use a common reference price.
- Cash is endowed at initialization and its sum remains fixed. With equal
  ownership a wealth Gini target cannot exceed the cash share held outside
  firms times the finite-sample concentration bound. Preflight checks the
  sampled bound again, including ties. Use null for raw weights and zero-cash
  stress tests. Report achieved Gini, including the equity claims.
- Firm profiles validate the support relevant to their family. Constant uses
  the center. Uniform uses the two bounds. Lognormal uses a positive median,
  a log standard deviation and explicit clipping bounds. Firm initial cash
  needs a positive combined liquidity weight when the envelope is positive.
  Smoothing, payout and adjustment responses are fractions with profile support
  in [0,1]. Capacity, productivity and wage multipliers are strictly positive.
- Anchor abscissas are ordered in the selected signal domain. Ordinates and
  final propensities lie in [0,1]. The four signal domains are rank in [0,1],
  nonnegative base CU of book wealth per person, nonnegative base CU of lagged
  disposable income per person per month and nonnegative months of cash
  resilience. Extrapolation is constant between the endpoint and domain edge.
- For k analytical classes supply k distinct labels, k−1 ordered percentile
  cuts within (0,1) and k−1 ordered nonnegative absolute boundaries in the
  selected criterion's units. The named presets set boundaries per criterion.
  Treat thresholds as conditional conventions when changing the classification
  measure. A value on a cutoff belongs to the higher absolute class.
- Accounts compare residuals to an absolute tolerance plus a relative
  tolerance times the scale of the compared levels or ledger legs. Cash and
  physical stocks cannot be negative. Endowments and flows use float64.

Household weights support uniform, unit-scale gamma, lognormal, Pareto and a
truncated lognormal body joined to a Pareto tail. Lognormal weights use log
mean zero. A Pareto exponent at or below one implies no finite population
mean and at or below two implies no finite population variance. Report the
realized finite-sample distribution. Targets use a monotone tilt of the drawn
weights. The tilted law may differ from its starting family.

All numerical defaults are illustrative. The forecast, cash constraint, wage
timing and payouts can influence activity. GDP, realized wealth inequality and
capital income shares are outputs. See [assumptions](ASSUMPTIONS.md) for the
research limits and deferred design questions.


## Ownership, input schema 2

Use the ownership section for weights, eligible pool, firm owner counts, custom
triples and the realized Spearman target. A single specified roster bound fixes
the count. With neither bound all eligible households are used in every firm.
For generated subsets report the actual population share with rights separately
from pool size. Custom weights must sum to one in every column. A cash Gini,
book wealth Gini or fixed individual book wealth can be specified at opening.
Only one of these targets can be active. Inexact or infeasible preflight
results are rejected with a stated reason. The model uses stable household IDs.
