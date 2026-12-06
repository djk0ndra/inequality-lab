# Assumptions, risks and decisions requested

**Status.** Proposed baseline for review. An internally balanced economy can
still have implausible behavior. The model is a counterfactual laboratory.
It has no fitted relationship between inequality and growth.

## What kind of statement is this?

| Kind | Examples | How to challenge it |
|---|---|---|
| Identity conditional on the boundary | two cash legs, stock continuity, cancellation of equity, three GDP measures | reject a run on reconciliation failure |
| Institutional restriction | closed economy, fixed money, no credit, no public operations initially | change the boundary explicitly and revise accounts |
| Measurement convention | posted-price inventories, book claims, fixed basket, class thresholds | recompute with alternative valuations and thresholds |
| Behavioral hypothesis | wage offers, adaptive forecasts, search, budgets, payout cap | vary shape, lag and strength, include null settings |
| Numerical design | monthly batches, limited search rounds, random streams, tolerance | test order, resolution, seeds and precision |
| Experimental input | endowments, Gini targets, capacities, horizon | hold controls fixed in pairs and report attained values |
| Empirical restriction | none yet | require provenance, sample, units, estimation and out-of-sample validation |

The ACE, heterogeneous-agent and mobility traditions motivate the questions.
The behavioral equations here are proposed rules. No paper's estimated
coefficients or empirical findings are imported. The inventory accounting
adaptation and its limits are cited in [Accounts](ACCOUNTING.md). Any future
borrowed mechanism needs its original source, assumptions, adaptation and limits.

## Ten decisions that affect interpretation

1. **Production and investment.** A production function using accumulating
   capital is incomplete without suppliers, payment, installation timing and
   depreciation. Start with bounded linear labor output and fixed capacity as
   a technological constraint with no tradable capital value. Introduce a
   convertible produced good, funded orders and next-month installation together.
   Then test a capital-dependent technology and separate equipment sector.
2. **Equity valuation.** Use proportional book claims and report cash alongside
   total wealth. A posted price increase can raise measured wealth without sales.
   Compare a haircut valuation and cash-only ranks. A market price needs actual
   trades and an explicit stale-price rule. Never infer returns from a quoted
   price alone. Dividend payment mechanically lowers ex-dividend equity.
3. **No banks or credit.** Payroll precedes sales and requires opening liquidity.
   Profitable firms can be unable to hire. A cash-starved economy may become
   inactive indefinitely. Report stranded cash, blocked payroll and zero-trade
   durations. Keep these paths in results. Vary initial firm liquidity and compare
   a less conservative funded matching rule before interpreting contractions.
4. **Income versus wealth.** Income is a period flow. Wealth includes liquid
   balances and claims at a date. Saving can be negative with nonnegative cash.
   Capital gains, liquidation and sales of shares are excluded from disposable
   income. Report both distributions, inflation-adjusted levels and cash poverty.
5. **Founding finance.** Defer entry until subscriptions can be reserved together.
   Require a funded minimum for equipment and first payroll. Release reservations
   on failure, allocate claims by paid amounts on success, permit production only
   after installation. A secondary sale cannot fund a firm. Specify incumbent
   dilution, zero-value recapitalization and residual liquidation before opening
   this market. Founder risk and barriers must be independently variable.
6. **Absolute classes.** Start with fixed real wealth thresholds common to every
   treatment. Compare real income and months of essential consumption separately.
   Deflating nominal boundaries incorrectly or refitting quantiles every month
   hides broad gains. Report threshold sensitivity, ties and empty classes.
   Labels express a convention without empirical status.
7. **Endogenous mobility.** Derive transitions by joining people over time.
   Jobs, spending and ownership affect positions. No transition probabilities
   are imposed. Compare multi-month income averages and sustained transitions
   to single-month labels. Rematching and repricing can create apparent mobility.
   Intergenerational conclusions require demography and inheritance.
8. **Event order.** Wages can be spent now, dividends next month. Forecasts use
   lagged requests. Batching and rationing remove first-come advantages. Compare
   delayed wage availability via earmarking, lagged payout decisions and contract
   retention as named variants. Never spend before receipt or use future sales.
9. **Artificial cycles.** Synchronized hiring, wage ceilings on vacancies,
   inventory correction and price feedback can oscillate even with no shocks.
   Compare fixed prices, lower gains, staggered adjustment cohorts and longer
   contracts. Inspect autocorrelation, spectra, stockouts and cash constraints
   by seed. Vary horizon and burn-in. A period tied to the scheduler or disappearing
   under mild timing changes is evidence of a design artifact. Do not smooth it away.
10. **Identification.** The same wealth Gini can conceal different liquidity,
    tails and ownership. Start with cash redistribution at fixed common claims,
    then vary ownership at fixed household cash and aggregate equity. Report
    the resulting joint distributions. At fixed total individual wealth, changing
    ownership requires offsetting cash and a feasibility check. These treatments
    answer different questions. No single aggregate contrast identifies a channel.

## Intervention protocol

Predeclare outcome (for example cumulative real output over months 1–36),
horizon, initialization family and treatment contrast. For each independent seed
pair scenarios using common latent draws. Report achieved initial conditions,
paired differences, median, quantiles, dispersion and Monte Carlo uncertainty.
Retain collapse paths and disclose rejected initializations. Repeat with alternative
tails at matched Gini. No default burn-in should remove distributional transients.

For mechanisms A and B run all four settings. Report the interaction
Y11 − Y10 − Y01 + Y00 within seed. A single ablation gives a conditional total
effect including feedback. It cannot establish an empirical causal effect.

| Channel | Matched intervention | Residual mechanisms to report |
|---|---|---|
| Consumption | flatten rank anchors at a fixed reference mean, keep offsets | liquidity caps, needs and reserve drawdown |
| Accumulation | disable new subscriptions and physical formation when available | cash saving and retained earnings remain, document depreciation |
| Human capital | hold skills fixed and disable education purchases | released cash and initial skill dispersion |
| Entry | suppress new founding orders | incumbent expansion and released funds |
| Ownership | equalize fractions at fixed firm books, separately test zero payout | wealth changes under equalization, retained cash under zero payout |
| Concentration | neutralize scale and size-dependent coefficients | search, history and competition can still concentrate sales |
| Redistribution | zero taxes and transfers together, hold opening treasury fixed | fiscal purchases require independent funding |

Only the minimal consumption and ownership variants apply initially. Record
every changed parameter and verify unrelated random keys. Do not label a switch
as eliminating a channel if budget constraints preserve part of it.

## Open choices before implementation

Recommend the above conventions for the first benchmark. The highest priorities
for review are the valuation of slow-moving stock, contract renewal versus full
monthly rematching, and whether the primary treatment is liquid wealth or total
ownership concentration. Keep absolute thresholds illustrative until a real
reference basket is chosen. Before Phase 2 resolve equipment priority under
rationing, installation costs, loss treatment, exit triggers and funding minima.
Before Phase 4 resolve tax incidence, illiquid wealth, education supply and
non-storable services. Record accepted changes with a model version.
