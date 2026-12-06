# Accounts and settlement

One period is a month. CU denotes nominal currency units and g denotes divisible goods.
A superscript or suffix 0 means opening and 1 means closing. Lowercase firm flows
below refer to one firm. Capitals in the matrices aggregate over agents. All amounts
are CU unless a quantity is explicitly named. In v0.2.0 there are households H,
firms F and an inactive treasury G with zero cash. No borrowing, interest, imports,
intermediates, taxes or fixed investment occur. Every payment settles immediately.

## Closing balance sheet

Positive positions are assets. E is issued equity at carrying value, V the value
of finished goods, K the net value of installed capital (zero initially and
throughout v0.2.0). Entries for claims and issuers use the same price.

| Position | H | F | G | Consolidated holders |
|---|---:|---:|---:|---:|
| Settlement tokens | M_H | M_F | M_G | M |
| Finished goods | 0 | V | 0 | V |
| Installed capital | 0 | K | 0 | K |
| Equity | E | −E | 0 | 0 |
| Net worth | M_H + E | 0 | M_G | M + V + K |

For firm j, E_j = m_j + V_j + K_j. Its owners hold fractions a_ij ≥ 0 summing
to one in each active column. The zero residual after subtracting issued claims
does not imply zero owner value. Household wealth b_i = m_i + Σ_j a_ij E_j.
Never add firms' underlying assets again to household wealth.

M is an endowed stock of settlement tokens with no active issuer. Report **private
wealth**, **cash** and **domestic real assets** separately. For a fully offset
financial balance sheet add a passive opening issuance account with liability M
and net worth −M, constant over time. Consolidation including that account leaves
V + K. It has no policy, payments or financing capacity. No bank is simulated.

## Cash transaction matrix

Receipts are positive. Each payment has a payer, recipient, amount, period, type
and unique event key. A reversal references its original. The first three rows
are active in v0.2.0. The remaining rows describe excluded operations.

| Payment | H | F | G | Sum |
|---|---:|---:|---:|---:|
| Wages | +W | −W | 0 | 0 |
| Consumption | −C | +C | 0 | 0 |
| Dividends | +D | −D | 0 | 0 |
| Household taxes | −T_H | 0 | +T_H | 0 |
| Profit taxes | 0 | −T_F | +T_F | 0 |
| Transfers | +B | 0 | −B | 0 |
| Public purchases of final goods | 0 | +G_p | −G_p | 0 |
| Primary equity, including founding | −U | +U | 0 | 0 |
| Liquidation proceeds | +L | −L | 0 | 0 |
| Secondary equity | +X − X | 0 | 0 | 0 |
| Interfirm equipment purchases | 0 | +I − I | 0 | 0 |

Within-sector net zeros retain both parties in the journal. Each column total
equals that sector's cash change. Withholding splits a gross payment into net
cash and a remittance, without charging tax twice. Limit public disbursements
to opening treasury cash plus taxes already collected. If commitments exceed
funds multiply all concurrent claims by funds / total claims. Carry unspent cash,
record unmet claims and make no implicit loans. Wealth tax needs an explicit
liquidity cap or arrears rule before activation.

## Transaction flow matrix in v0.2.0

Separate current (c) and accumulation (a) accounts. J is inventory formation at
current prices and S is saving. Asset acquisition enters with a minus sign in
accumulation. Each row and **each column** sums to zero after settlement.
The inactive treasury has zero entries. No equity units change hands in this phase.

| Flow | H c | H a | F c | F a |
|---|---:|---:|---:|---:|
| Consumption | −C | 0 | +C | 0 |
| Wages | +W | 0 | −W | 0 |
| Dividends | +D | 0 | −D | 0 |
| Inventory formation | 0 | 0 | +J | −J |
| Household saving | −S_H | +S_H | 0 | 0 |
| Firm saving | 0 | 0 | −S_F | +S_F |
| Change in cash | 0 | −ΔM_H | 0 | −ΔM_F |

Thus S_H = W + D − C = ΔM_H, S_F = C + J − W − D = ΔM_F + J,
S_H + S_F = J and ΔM_H + ΔM_F = 0. A household may dissave.
Retained earnings raise the carrying value of unchanged shares. This change
enters the owners' valuation bridge only once. It is not another payment.

## Inventory, profit, valuation and GDP

A single posted producer price p_j applies to all of firm j's transactions
during the month. Let q be output, s sales volume, n inventory and w payroll.
No waste or discounting in Phase 1. Goods cannot be sold twice.

~~~text
n1 = n0 + q − s ≥ 0                  r = p s
V0 = p_previous n0                   V1 = p n1
j = p (q − s)                        h = (p − p_previous) n0
V1 − V0 = j + h                      π = r + j − w = p q − w
m1 − m0 = r − w − d                  E1 − E0 = π − d + h
Δb_i = wage_i + dividend_i − spending_i + Σ_j a_ij ΔE_j
GDP_output = Σ p q = C + J = W + Σ π = GDP_income
GDP_volume = p_base Σ q              J = Σ j
~~~

Here π is operating surplus including current production held in stock.
Show cash margin r − w alongside it. Neither unrealized repricing h nor dividend
d is output. A sale from old stock can raise expenditure while J offsets it.
Report wage and surplus shares only for positive nominal GDP. Gross equals net
in Phase 1. With investment and government add final fixed formation and public
purchases to expenditure, deduct intermediate use from production, and add
depreciation back to net surplus for gross income. Never count transfers or
equity trades as production.

The inventory convention adapts the [2008 SNA, §§10.118–120](https://unstats.un.org/unsd/nationalaccount/docs/2008SNA-ConceptsBrief.pdf#page=146).
A constant within-month price makes the entry and withdrawal calculation exact
under the model's assumptions. Posted prices can overvalue unsold stock.
Phase 1A exposes discounted wealth as a separate valuation series using a
fraction of stock valued at the lower of the quote and the base price. Stock age
requires lot tracking in a later phase. Keep discounts out of production GDP.

## Worked acceptance case

One firm opens with 40 cash and 2 units priced at 5. Households hold 60 cash
and all shares. New price 6, payroll 12, output 4, sales 3, dividends 3
(half the cash surplus, with a nonbinding reserve). Closing stock is 3.
Revenue 18, J = 6, holding gain 2, operating surplus 12, GDP 24. Cash closes
at 57 for households and 43 for the firm. Saving is −3 and 9 respectively.
Equity rises from 50 to 61. Household wealth rises from 110 to 118, including
the 2 holding gain. Total cash remains 100. Paying another dividend would
shift cash and reduce equity by the same amount.

## Settlement and future capital

Validate aggregate debits against available balances before committing a batch.
Move goods and both cash legs atomically. Reject insufficient funds, nonfinite
values, duplicate keys, negative quantities or invalid owners. Stop on a failed
invariant and retain the last valid boundary. Never repair drift by injecting cash.
Use float64 with the tolerances in [Parameters](PARAMETERS.md), compensated totals
and deterministic allocation of any rounding remainder to the largest funded
leg when weights differ. Equal allocations preserve ties within tolerance.
Log residuals. Quantities below tolerance may be treated as exhausted for matching.

The following capital operations are reserved for a possible future model.
Within such a model reserve a portion of the same reproducible good for conversion.
A purchased unit leaves seller stock once and becomes installed capital at
acquisition cost next month. Own production for installation moves from stock
to capital at the same transfer value without cash. Record final use as fixed
formation, never also as consumption. With conversion efficiency η and depreciation
δ, physical k1 = (1−δ)k0 + η i_units and book K1 = (1−δ)K0 + I_cost,
before disposals. Charge δK0 to net profit without paying anyone. Used asset
sales transfer title and cash, with zero new aggregate formation.

For new funding U at pre-money book value E > 0, multiply old fractions by
E/(E+U) and add u_i/(E+U) for each subscriber, Σu_i = U. Founders of an
empty firm split claims by paid contributions. Reject zero funding or require
an explicit recapitalization protocol for a distressed existing firm with E = 0.
A secondary sale transfers existing fractions and cash between owners only.

On exit freeze new orders, cancel unfilled commitments, release labor and
settle funded obligations first. Sell remaining goods to funded final buyers or
transfer them as stock to another firm. Auction usable equipment as existing
assets. Record unsold write-offs as exceptional volume losses outside ordinary
production, disclose them separately, then distribute residual cash by final
shares, cancel claims and retire the ID. Liquidation returns capital separately
from income. Reconcile cash, quantities, losses and ownership before removal.


## Fixed heterogeneous claims in v0.2.0

At every boundary E_j = m_j^F + p_j n_j. The fixed rights matrix A is N × F,
with nonnegative entries and unit column sums. Dollars of household equity
claims are A E and dividend receipts are A D. Consolidation eliminates equity
claims against the issuer. The aggregate household book position remains total
cash plus finished goods. Dividends reallocate cash and lower the value of the
firm net assets as recorded in the same accounting bridge. Inventory holding
gains are measured separately from production.

The decomposition for a group fixed at opening sums wages, dividends and
purchases during the interval and computes equity change between its two
boundaries. The latter equals its shares of retained operating surplus and
inventory revaluation. Report both the wealth and equity residuals. Rights
are claims on firm net assets and payouts. There is no physical capital,
new issuance, trade of shares or valuation based on a securities market.
