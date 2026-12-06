# Parameter reference

Generated from the versioned model schema. CU denotes currency units.

## Economy Configuration

| Parameter | Symbol | Meaning | Unit | Domain | Default | Category | Rule | Status | Mode |
|---|---|---|---|---|---|---|---|---|---|
| schema_version | v_cfg | Scenario schema version | version | 2 | 2 | Numerical settings | Migrate Phase 1 snapshots to equal ownership | Implemented | Advanced |
| households | N | Number of working adults | person | [1, 100000] | 1000 | Initial conditions | Fixed labor force | Implemented | Basic |
| firms | F | Number of firms | firm | [1, 10000] | 10 | Initial conditions | Fixed seller count | Implemented | Basic |
| months | T | Run horizon | month | [1, 10000] | 36 | Numerical settings | Number of verified steps | Implemented | Advanced |
| cash_per_person | M/N | Endowed settlement tokens per person | CU/person | [0, 1000000000.0] | 100.0 | Initial conditions | Initialize conserved cash M | Implemented | Basic |
| firm_cash_share | φ | Initial share of cash allotted to firms | fraction | [0, 1] | 0.1 | Initial conditions | Split money into household and firm envelopes | Implemented | Basic |
| base_price | p₀ | Initial posted price and volume reference price | CU/good | (0, 1000000.0] | 12.0 | Initial conditions | Initialize offers and real output index | Implemented | Basic |
| initial_utilization | u₀ | Starting forecast as share of capacity | fraction | [0, 1] | 0.7 | Initial conditions | Initialize forecast e | Implemented | Basic |
| wage_timing | lag_w | When wages become spendable | choice | before_shopping, after_shopping | "before_shopping" | Institutional restrictions | Earmark current wages in delay variant | Implemented | Basic |

## Population & Initial Distributions

| Parameter | Symbol | Meaning | Unit | Domain | Default | Category | Rule | Status | Mode |
|---|---|---|---|---|---|---|---|---|---|
| population.weight_family | family | Cash weight distribution | choice | uniform, gamma, lognormal, pareto, joined_tail | "lognormal" | Initial conditions | Draw positive base weights | Implemented | Basic |
| population.log_spread | σ | Cash lognormal log spread | fraction | (0, 6] | 1.0 | Initial conditions | Initial draw | Implemented | Basic |
| population.uniform_low | a | Cash uniform lower weight | weight | (0, 1000000.0] | 0.5 | Initial conditions | Initial draw | Implemented | Basic |
| population.uniform_high | b | Cash uniform upper weight | weight | (0, 1000000.0] | 1.5 | Initial conditions | Initial draw | Implemented | Basic |
| population.gamma_shape | k | Cash gamma shape | fraction | [0.05, 100] | 2.0 | Initial conditions | Initial draw | Implemented | Basic |
| population.pareto_shape | a | Cash Pareto tail exponent | fraction | [0.05, 100] | 2.5 | Initial conditions | u exp(E/a) | Implemented | Basic |
| population.tail_threshold | u | Cash Pareto minimum and join point | weight | [0.001, 1000000.0] | 2.0 | Initial conditions | Split body from tail | Implemented | Basic |
| population.tail_mass | τ | Joined distribution probability of Pareto tail | fraction | [0, 1] | 0.1 | Initial conditions | Mixture selection | Implemented | Basic |
| population.target_gini | G* | Target initial book Gini. Null uses raw draws | fraction | [0, 1) or null | 0.45 | Initial conditions | Calibrate rank-preserving cash tilt | Implemented | Basic |
| population.cash_gini_target | G_M* | Target initial household cash Gini | fraction | [0, 1) or null | null | Initial conditions | Calibrate cash independently of equity | Implemented | Basic |
| population.fixed_book_wealth | b_0* | Fixed initial individual book wealth by household ID | CU/person | array or null | null | Initial conditions | Derive cash as book wealth minus opening claims in a feasible matched intervention | Implemented | Basic |
| population.skill_low | h_min | Minimum worker efficiency | efficiency | [0.001, 100] | 0.8 | Initial conditions | Uniform skill draw | Implemented | Basic |
| population.skill_high | h_max | Maximum worker efficiency | efficiency | [0.001, 100] | 1.2 | Initial conditions | Uniform skill draw | Implemented | Basic |

## Ownership Structure

| Parameter | Symbol | Meaning | Unit | Domain | Default | Category | Rule | Status | Mode |
|---|---|---|---|---|---|---|---|---|---|
| ownership.family | A family | Distribution of fixed firm shares | choice | equal, concentrated, lognormal, pareto, custom | "equal" | Initial conditions | Initialize normalized claim columns | Implemented | Basic |
| ownership.owner_fraction | π_A | Eligible population share for generated ownership | fraction | (0, 1] | 1.0 | Initial conditions | Pool size is ceil(π_A N) | Implemented | Basic |
| ownership.min_owners | k_min | Minimum firm owners. Null uses the other bound or entire pool | persons/firm | [1, 100000] or null | null | Initial conditions | Lower bound of owner count draw | Implemented | Basic |
| ownership.max_owners | k_max | Maximum firm owners. Null uses the other bound or entire pool | persons/firm | [1, 100000] or null | null | Initial conditions | Upper bound of owner count draw | Implemented | Basic |
| ownership.concentration | η_A | Power on descending rank in concentrated portfolios | fraction | (0, 12] | 2.0 | Initial conditions | Weights are proportional to descending rank raised to −η_A | Implemented | Basic |
| ownership.log_spread | σ_A | Log spread of lognormal ownership weights | fraction | (0, 6] | 1.0 | Initial conditions | Generate lognormal share weights | Implemented | Basic |
| ownership.pareto_shape | α_A | Pareto exponent of ownership weights | fraction | [0.1, 50] | 2.0 | Initial conditions | Generate Pareto share weights | Implemented | Basic |
| ownership.rank_target | ρ_s* | Target Spearman correlation between opening cash and book claims | correlation | [-1, 1] or null | null | Initial conditions | Reassign anonymous portfolios by cash rank or check explicit owners | Implemented | Basic |
| ownership.rank_tolerance | ε_ρ | Tolerance for achieved ownership rank correlation | correlation | [1e-08, 0.1] | 0.01 | Initial conditions | Reject unachieved target | Implemented | Basic |
| ownership.entries | A_ij | Custom ownership triples, zero-based household, firm and share | IDs and fraction | array | [] | Initial conditions | Verify complete fixed columns with nonnegative shares | Implemented | Basic |

## Business Configuration

| Parameter | Symbol | Meaning | Unit | Domain | Default | Category | Rule | Status | Mode |
|---|---|---|---|---|---|---|---|---|---|
| business.capacity.family | family | Relative monthly capacity. Opening distribution family | choice | constant, uniform, lognormal | "constant" | Initial conditions | Draw once by firm ID. Caps output | Implemented | Advanced |
| business.capacity.center | c | Relative monthly capacity. Constant or lognormal median | N/F goods/month | [0.000001, 1e9] for active values | 1.0 | Initial conditions | c exp(spread Z). Caps output | Implemented | Advanced |
| business.capacity.spread | σ | Relative monthly capacity. Lognormal log spread | fraction | [0, 4] | 0.2 | Initial conditions | Draw multiplier. Caps output | Implemented | Advanced |
| business.capacity.low | l | Relative monthly capacity. Uniform minimum or lognormal lower clip | N/F goods/month | [0.000001, 1e9] for active values | 0.1 | Initial conditions | Draw support. Caps output | Implemented | Advanced |
| business.capacity.high | u | Relative monthly capacity. Uniform maximum or lognormal upper clip | N/F goods/month | [0.000001, 1e9] for active values | 3.0 | Initial conditions | Draw support. Caps output | Implemented | Advanced |
| business.productivity.family | family | Output per effective worker. Opening distribution family | choice | constant, uniform, lognormal | "constant" | Initial conditions | Draw once by firm ID. Multiplies effective labor | Implemented | Advanced |
| business.productivity.center | c | Output per effective worker. Constant or lognormal median | goods/efficiency-month | [0.000001, 1e9] for active values | 1.0 | Initial conditions | c exp(spread Z). Multiplies effective labor | Implemented | Advanced |
| business.productivity.spread | σ | Output per effective worker. Lognormal log spread | fraction | [0, 4] | 0.2 | Initial conditions | Draw multiplier. Multiplies effective labor | Implemented | Advanced |
| business.productivity.low | l | Output per effective worker. Uniform minimum or lognormal lower clip | goods/efficiency-month | [0.000001, 1e9] for active values | 0.1 | Initial conditions | Draw support. Multiplies effective labor | Implemented | Advanced |
| business.productivity.high | u | Output per effective worker. Uniform maximum or lognormal upper clip | goods/efficiency-month | [0.000001, 1e9] for active values | 3.0 | Initial conditions | Draw support. Multiplies effective labor | Implemented | Advanced |
| business.wage_multiplier.family | family | Productivity-adjusted offer multiplier. Opening distribution family | choice | constant, uniform, lognormal | "constant" | Initial conditions | Draw once by firm ID. Scales wage offer | Implemented | Advanced |
| business.wage_multiplier.center | c | Productivity-adjusted offer multiplier. Constant or lognormal median | fraction | [0.000001, 1e9] for active values | 1.0 | Initial conditions | c exp(spread Z). Scales wage offer | Implemented | Advanced |
| business.wage_multiplier.spread | σ | Productivity-adjusted offer multiplier. Lognormal log spread | fraction | [0, 4] | 0.2 | Initial conditions | Draw multiplier. Scales wage offer | Implemented | Advanced |
| business.wage_multiplier.low | l | Productivity-adjusted offer multiplier. Uniform minimum or lognormal lower clip | fraction | [0.000001, 1e9] for active values | 0.1 | Initial conditions | Draw support. Scales wage offer | Implemented | Advanced |
| business.wage_multiplier.high | u | Productivity-adjusted offer multiplier. Uniform maximum or lognormal upper clip | fraction | [0.000001, 1e9] for active values | 3.0 | Initial conditions | Draw support. Scales wage offer | Implemented | Advanced |
| business.liquidity_weight.family | family | Relative share of initial firm liquidity. Opening distribution family | choice | constant, uniform, lognormal | "constant" | Initial conditions | Draw once by firm ID. Normalize over firms | Implemented | Advanced |
| business.liquidity_weight.center | c | Relative share of initial firm liquidity. Constant or lognormal median | weight | [0, 1e9] for active values | 1.0 | Initial conditions | c exp(spread Z). Normalize over firms | Implemented | Advanced |
| business.liquidity_weight.spread | σ | Relative share of initial firm liquidity. Lognormal log spread | fraction | [0, 4] | 0.2 | Initial conditions | Draw multiplier. Normalize over firms | Implemented | Advanced |
| business.liquidity_weight.low | l | Relative share of initial firm liquidity. Uniform minimum or lognormal lower clip | weight | [0, 1e9] for active values | 0.0 | Initial conditions | Draw support. Normalize over firms | Implemented | Advanced |
| business.liquidity_weight.high | u | Relative share of initial firm liquidity. Uniform maximum or lognormal upper clip | weight | [0, 1e9] for active values | 3.0 | Initial conditions | Draw support. Normalize over firms | Implemented | Advanced |
| business.payout.family | family | Dividend share. Opening distribution family | choice | constant, uniform, lognormal | "constant" | Initial conditions | Draw once by firm ID. Multiplies distributable surplus | Implemented | Advanced |
| business.payout.center | c | Dividend share. Constant or lognormal median | fraction | [0, 1] for active values | 0.5 | Initial conditions | c exp(spread Z). Multiplies distributable surplus | Implemented | Advanced |
| business.payout.spread | σ | Dividend share. Lognormal log spread | fraction | [0, 4] | 0.2 | Initial conditions | Draw multiplier. Multiplies distributable surplus | Implemented | Advanced |
| business.payout.low | l | Dividend share. Uniform minimum or lognormal lower clip | fraction | [0, 1] for active values | 0.0 | Initial conditions | Draw support. Multiplies distributable surplus | Implemented | Advanced |
| business.payout.high | u | Dividend share. Uniform maximum or lognormal upper clip | fraction | [0, 1] for active values | 1.0 | Initial conditions | Draw support. Multiplies distributable surplus | Implemented | Advanced |
| business.reserve.family | family | Liquidity retained after payout. Opening distribution family | choice | constant, uniform, lognormal | "constant" | Initial conditions | Draw once by firm ID. Caps disbursement | Implemented | Advanced |
| business.reserve.center | c | Liquidity retained after payout. Constant or lognormal median | CU | [0, 1e9] for active values | 0.0 | Initial conditions | c exp(spread Z). Caps disbursement | Implemented | Advanced |
| business.reserve.spread | σ | Liquidity retained after payout. Lognormal log spread | fraction | [0, 4] | 0.2 | Initial conditions | Draw multiplier. Caps disbursement | Implemented | Advanced |
| business.reserve.low | l | Liquidity retained after payout. Uniform minimum or lognormal lower clip | CU | [0, 1e9] for active values | 0.0 | Initial conditions | Draw support. Caps disbursement | Implemented | Advanced |
| business.reserve.high | u | Liquidity retained after payout. Uniform maximum or lognormal upper clip | CU | [0, 1e9] for active values | 100.0 | Initial conditions | Draw support. Caps disbursement | Implemented | Advanced |
| business.demand_speed.family | family | Request smoothing speed. Opening distribution family | choice | constant, uniform, lognormal | "constant" | Initial conditions | Draw once by firm ID. Weight on prior requests | Implemented | Advanced |
| business.demand_speed.center | c | Request smoothing speed. Constant or lognormal median | fraction | [0, 1] for active values | 0.3 | Initial conditions | c exp(spread Z). Weight on prior requests | Implemented | Advanced |
| business.demand_speed.spread | σ | Request smoothing speed. Lognormal log spread | fraction | [0, 4] | 0.2 | Initial conditions | Draw multiplier. Weight on prior requests | Implemented | Advanced |
| business.demand_speed.low | l | Request smoothing speed. Uniform minimum or lognormal lower clip | fraction | [0, 1] for active values | 0.0 | Initial conditions | Draw support. Weight on prior requests | Implemented | Advanced |
| business.demand_speed.high | u | Request smoothing speed. Uniform maximum or lognormal upper clip | fraction | [0, 1] for active values | 1.0 | Initial conditions | Draw support. Weight on prior requests | Implemented | Advanced |
| business.price_pressure.family | family | Capacity pressure price response. Opening distribution family | choice | constant, uniform, lognormal | "constant" | Initial conditions | Draw once by firm ID. Log price gain | Implemented | Advanced |
| business.price_pressure.center | c | Capacity pressure price response. Constant or lognormal median | fraction | [0, 1] for active values | 0.025 | Initial conditions | c exp(spread Z). Log price gain | Implemented | Advanced |
| business.price_pressure.spread | σ | Capacity pressure price response. Lognormal log spread | fraction | [0, 4] | 0.2 | Initial conditions | Draw multiplier. Log price gain | Implemented | Advanced |
| business.price_pressure.low | l | Capacity pressure price response. Uniform minimum or lognormal lower clip | fraction | [0, 1] for active values | 0.0 | Initial conditions | Draw support. Log price gain | Implemented | Advanced |
| business.price_pressure.high | u | Capacity pressure price response. Uniform maximum or lognormal upper clip | fraction | [0, 1] for active values | 0.2 | Initial conditions | Draw support. Log price gain | Implemented | Advanced |
| business.price_cost.family | family | Price response to wage costs. Opening distribution family | choice | constant, uniform, lognormal | "constant" | Initial conditions | Draw once by firm ID. Log cost gap gain | Implemented | Advanced |
| business.price_cost.center | c | Price response to wage costs. Constant or lognormal median | fraction | [0, 1] for active values | 0.15 | Initial conditions | c exp(spread Z). Log cost gap gain | Implemented | Advanced |
| business.price_cost.spread | σ | Price response to wage costs. Lognormal log spread | fraction | [0, 4] | 0.2 | Initial conditions | Draw multiplier. Log cost gap gain | Implemented | Advanced |
| business.price_cost.low | l | Price response to wage costs. Uniform minimum or lognormal lower clip | fraction | [0, 1] for active values | 0.0 | Initial conditions | Draw support. Log cost gap gain | Implemented | Advanced |
| business.price_cost.high | u | Price response to wage costs. Uniform maximum or lognormal upper clip | fraction | [0, 1] for active values | 1.0 | Initial conditions | Draw support. Log cost gap gain | Implemented | Advanced |

## Behavioral Functions

| Parameter | Symbol | Meaning | Unit | Domain | Default | Category | Rule | Status | Mode |
|---|---|---|---|---|---|---|---|---|---|
| behavior.argument | x | Opening consumption signal | signal-dependent | wealth_rank, real_wealth, lagged_real_income, resilience | "wealth_rank" | Behavioral coefficients | Linear interpolation abscissa | Implemented | Basic |
| behavior.anchors | (x,y) | Ordered consumption anchors | signal unit and fraction | ≥2 ordered points, x in signal domain, y in [0,1] | [[0.0, 0.8], [1.0, 0.8]] | Behavioral coefficients | Linear interpolation with constant tails | Implemented | Basic |
| behavior.enabled | on | Enable signal effect | boolean | boolean | true | Behavioral coefficients | Select curve or constant | Implemented | Basic |
| behavior.constant | θ₀ | Spending fraction when curve is disabled | fraction | [0, 1] | 0.8 | Behavioral coefficients | Multiply available wage income | Implemented | Basic |
| behavior.offset | ε | Half-width of persistent individual deviation | fraction | [0, 1] | 0.04 | Behavioral coefficients | Sample once, then clip propensity | Implemented | Basic |
| behavior.needs | n_min | Desired necessities floor | goods/month | [0, 1000000.0] | 0.0 | Behavioral coefficients | Multiply by last basket price | Implemented | Basic |
| behavior.buffer | buffer | Cash reserve threshold for drawdown | goods | [0, 1000000.0] | 1.0 | Behavioral coefficients | Multiply by last basket price | Implemented | Basic |
| behavior.draw_rate | δ_m | Monthly draw from excess cash | fraction | [0, 1] | 0.02 | Behavioral coefficients | Multiply cash above buffer | Implemented | Basic |

## Labor & Goods Markets

| Parameter | Symbol | Meaning | Unit | Domain | Default | Category | Rule | Status | Mode |
|---|---|---|---|---|---|---|---|---|---|
| labor.wage | w₀ | Base wage | CU/efficiency-month | (0, 1000000.0] | 10.0 | Behavioral coefficients | Base of firm's wage offer | Implemented | Basic |
| labor.reservation | r | Reservation wage | CU/contract | [0, 1000000.0] | 8.0 | Institutional restrictions | Accept only offers at or above it | Implemented | Basic |
| labor.tightness_gain | γ | Wage response to vacancies | fraction | [0, 1] | 0.04 | Behavioral coefficients | Multiply prior unfilled fraction | Implemented | Basic |
| labor.search | s | Search probability when unplaced | fraction | [0, 1] | 1.0 | Behavioral coefficients | Random matching participation | Implemented | Basic |
| labor.retention | r_c | Incumbent renewal probability | fraction | [0, 1] | 0.0 | Behavioral coefficients | Funded renewal lottery | Implemented | Basic |
| labor.voluntary_search | s_v | Probability incumbent leaves to search | fraction | [0, 1] | 0.0 | Behavioral coefficients | Before renewal lottery | Implemented | Basic |
| labor.sample | k_L | Employers sampled per round | firms | [1, 32] | 3 | Numerical settings | Sample available vacancies | Implemented | Advanced |
| labor.rounds | R_L | Labor matching rounds | rounds | [1, 32] | 3 | Numerical settings | Maximum attempts | Implemented | Advanced |
| goods.sample | k_G | Sellers sampled per round | firms | [1, 32] | 3 | Numerical settings | Sample offers | Implemented | Advanced |
| goods.rounds | R_G | Goods matching rounds | rounds | [1, 32] | 3 | Numerical settings | Maximum attempts | Implemented | Advanced |
| goods.price_sensitivity | β | Buyer relative price sensitivity | fraction | [0, 100] | 2.0 | Behavioral coefficients | Log probability weights | Implemented | Basic |
| goods.price_min | p_min | Price floor | CU/good | [1e-06, 1000000.0] | 1.0 | Institutional restrictions | Clip posted price | Implemented | Basic |
| goods.price_max | p_max | Price ceiling | CU/good | [1e-06, 1000000.0] | 120.0 | Institutional restrictions | Clip posted price | Implemented | Basic |
| goods.markup | μ | Cost reference markup | fraction | (-1, 100] | 0.2 | Behavioral coefficients | Scale wage cost target | Implemented | Basic |
| goods.stock_months | ν | Target goods inventory | months of expected demand | [0, 12] | 0.15 | Behavioral coefficients | Stock target = νe | Implemented | Basic |

## Social Stratification

| Parameter | Symbol | Meaning | Unit | Domain | Default | Category | Rule | Status | Mode |
|---|---|---|---|---|---|---|---|---|---|
| measurement.classes.measure | m | Class criterion | choice | wealth, cash, adjusted_wealth, income, disposable_income, resilience | "wealth" | Measurement conventions | Select measured closing variable | Implemented | Advanced |
| measurement.classes.labels | labels | Distinct ordered analytical names | text | distinct nonblank labels, one more than cuts | ["Vulnerable", "Working", "Lower middle", "Upper middle", "Affluent", "Elite"] | Measurement conventions | Label consecutive bins | Implemented | Advanced |
| measurement.classes.percentiles | q | Relative interior cuts | fraction | ordered cuts in (0,1) | [0.2, 0.5, 0.75, 0.9, 0.99] | Measurement conventions | Bin midranks in [0,1] | Implemented | Advanced |
| measurement.classes.thresholds | b | Absolute interior cuts | base CU or months | ordered nonnegative cuts | [25.0, 60.0, 100.0, 180.0, 400.0] | Measurement conventions | Bin levels in criterion units | Implemented | Advanced |
| measurement.essentials | g_e | Reference essential monthly basket | goods/month | (0, 1000000.0] | 1.0 | Measurement conventions | Scale cash resilience signal and series | Implemented | Basic |
| measurement.stock_haircut | a_I | Fraction of lower inventory valuation retained | fraction | [0, 1] | 0.5 | Measurement conventions | Alternative inventory wealth only | Implemented | Basic |
| measurement.size_cuts | L_cut | Medium and large employment thresholds | workers | two increasing positive worker counts | [10, 50] | Measurement conventions | Group firms by realized employment | Implemented | Basic |

## Numerical & Advanced Settings

| Parameter | Symbol | Meaning | Unit | Domain | Default | Category | Rule | Status | Mode |
|---|---|---|---|---|---|---|---|---|---|
| numerical.seed | seed | Master random seed | integer | [0, 18446744073709551616) | 42 | Numerical settings | Initialize keyed streams | Implemented | Advanced |
| numerical.snapshot_every | Δs | Individual snapshot interval. Zero retains boundaries only | month | [0, 10000] | 12 | Numerical settings | Store opening, periodic and final distributions | Implemented | Advanced |
| numerical.gini_tolerance | ε_G | Initial Gini calibration tolerance | fraction | [1e-10, 0.01] | 0.0001 | Numerical settings | Reject infeasible or inaccurate targets | Implemented | Advanced |
| numerical.atol | ε_a | Absolute accounting tolerance | CU or goods | (0, 1e-06] | 1e-09 | Numerical settings | Validate residual by unit | Implemented | Advanced |
| numerical.rtol | ε_r | Relative accounting tolerance | fraction | (0, 1e-09] | 1e-12 | Numerical settings | Scale reconciliation residual | Implemented | Advanced |

## Deferred controls

| Section | Mechanism | Availability |
|---|---|---|
| Social Mobility | Longitudinal mobility controls | Phase 3 |
| Institutions & Policy | Taxes, public purchases and transfers | Phase 4 |
| Business Configuration | Entry, exit, installed capital and equity markets | Phase 2 |
| Business Configuration | Behavioral profiles by firm size | Phase 2 |
