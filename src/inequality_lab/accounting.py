"""Atomic settlement and stock-flow reconciliation for one proposed month."""

from dataclasses import dataclass
from math import fsum

import numpy as np

from .state import split
from .ownership import SparseClaims, apply_claims


class AccountingError(ValueError):
    """A proposed posting or period cannot be committed."""


def totals(ids, values, count):
    return np.bincount(ids, weights=values, minlength=count)


def assert_amounts(label, values):
    if np.any(~np.isfinite(values)) or np.any(values < 0):
        raise AccountingError(f"{label}: negative or nonfinite amount")


def assert_ids(label, ids, count):
    if ids.ndim != 1 or ids.dtype.kind not in "iu" or np.any(ids < 0) or np.any(ids >= count):
        raise AccountingError(f"{label}: invalid agent ID")


def _group_debits(ids, values, balances, label):
    aggregate = totals(ids, values, len(balances))
    # A group near its limit requires correctly rounded summation.
    for payer in np.flatnonzero(aggregate > balances):
        aggregate[payer] = fsum(values[ids == payer])
    if (overdrawn := np.flatnonzero(aggregate > balances)).size:
        raise AccountingError(f"{label}: overdraft by IDs {overdrawn[:8].tolist()}")
    return aggregate


@dataclass(slots=True)
class Ledger:
    household_cash: np.ndarray
    firm_cash: np.ndarray
    inventory: np.ndarray
    wages: np.ndarray
    spending: np.ndarray
    dividend_income: np.ndarray
    payroll: np.ndarray
    sales: np.ndarray
    revenue: np.ndarray
    distributions: np.ndarray
    posted: set

    @classmethod
    def open(cls, state):
        n, f = len(state.household_cash), len(state.firm_cash)
        return cls(state.household_cash.copy(), state.firm_cash.copy(), state.inventory.copy(),
                   *(np.zeros(n) for _ in range(3)), *(np.zeros(f) for _ in range(4)), set())

    def _unique(self, category, batch):
        key = (category, batch)
        if key in self.posted:
            raise AccountingError(f"duplicate posting: {key}")
        return key

    def payroll_and_output(self, employees, employers, wages, output):
        key = self._unique("payroll_and_output", 0)
        assert_ids("workers", employees, len(self.household_cash))
        assert_ids("employers", employers, len(self.firm_cash))
        if employees.shape != employers.shape or employees.shape != wages.shape:
            raise AccountingError("payroll legs have inconsistent shapes")
        if len(np.unique(employees)) != len(employees):
            raise AccountingError("multiple contracts for a worker")
        if output.shape != self.inventory.shape:
            raise AccountingError("output does not match firm count")
        assert_amounts("wages", wages)
        assert_amounts("output", output)
        debit = _group_debits(employers, wages, self.firm_cash, "payroll")
        cash_h = self.household_cash.copy()
        cash_h[employees] += wages
        assert_amounts("household balance", cash_h)
        inventory = self.inventory + output
        assert_amounts("produced inventory", inventory)
        self.household_cash, self.inventory = cash_h, inventory
        self.firm_cash -= debit
        self.wages[employees] = wages
        self.payroll[:] = debit
        self.posted.add(key)

    def goods(self, round_, buyers, sellers, units, prices):
        key = self._unique("goods", round_)
        assert_ids("buyers", buyers, len(self.household_cash))
        assert_ids("sellers", sellers, len(self.firm_cash))
        if buyers.shape != sellers.shape or buyers.shape != units.shape or prices.shape != self.inventory.shape:
            raise AccountingError("goods legs have inconsistent shapes")
        if len(np.unique(buyers)) != len(buyers):
            raise AccountingError("more than one order per buyer in a goods batch")
        assert_amounts("goods", units)
        if np.any(prices <= 0) or np.any(~np.isfinite(prices)):
            raise AccountingError("invalid goods price")
        payments = units * prices[sellers]
        assert_amounts("spending", payments)
        if np.any(payments > self.household_cash[buyers]):
            raise AccountingError("goods order exceeds buyer cash")
        sold = _group_debits(sellers, units, self.inventory, "goods stock")
        revenue = totals(sellers, payments, len(self.firm_cash))
        closing_firm_cash = self.firm_cash + revenue
        assert_amounts("firm balance", closing_firm_cash)

        self.household_cash[buyers] -= payments
        self.spending[buyers] += payments
        self.firm_cash = closing_firm_cash
        self.inventory -= sold
        self.sales += sold
        self.revenue += revenue
        self.posted.add(key)
        return payments

    def dividends(self, payments, ownership, atol, rtol):
        key = self._unique("dividends", 0)
        n, f = len(self.household_cash), len(self.firm_cash)
        valid = ((ownership.households, ownership.firms) == (n, f)
                 if isinstance(ownership, SparseClaims) else ownership.shape == (n,))
        if not valid or payments.shape != self.firm_cash.shape:
            raise AccountingError("dividend legs have inconsistent shapes")
        assert_amounts("dividend", payments)
        if np.any(payments > self.firm_cash):
            raise AccountingError("unfunded dividend")
        if isinstance(ownership, SparseClaims):
            received = apply_claims(ownership, payments)
            expected = fsum(payments)
            residual = expected - fsum(received)
            if abs(residual) > atol + rtol * expected:
                raise AccountingError("ownership claims do not reconcile the dividend legs")
            if residual:
                received[received.argmax()] += residual
        else:
            assert_amounts("ownership", ownership)
            if abs(fsum(ownership) - 1) > atol + rtol:
                raise AccountingError("equity fractions must sum to one")
            received = split(fsum(payments), ownership)
        assert_amounts("dividend income", received)
        closing_cash = self.household_cash + received
        assert_amounts("household balance", closing_cash)
        self.firm_cash -= payments
        self.household_cash = closing_cash
        self.distributions[:] = payments
        self.dividend_income[:] = received
        self.posted.add(key)


def reconcile(economy, opening, ledger, prices, output):
    """Check individually posted changes against stocks and independent GDP measures."""
    settings = economy.scenario.numerical
    formation = prices * (output - ledger.sales)
    holding_gain = (prices - opening.prices) * opening.inventory
    surplus = ledger.revenue + formation - ledger.payroll
    income = ledger.wages + ledger.dividend_income
    stock_value = prices * ledger.inventory
    previous_value = opening.prices * opening.inventory
    equity = ledger.firm_cash + stock_value
    opening_equity = opening.firm_cash + previous_value
    production_gdp = fsum(prices * output)
    spending_gdp = fsum(ledger.spending) + fsum(formation)
    income_gdp = fsum(ledger.wages) + fsum(surplus)
    cash = fsum(ledger.household_cash) + fsum(ledger.firm_cash)
    checks = {
        "cash": (cash, economy.money, economy.money),
        "household_cash": (ledger.household_cash, opening.household_cash + income - ledger.spending, opening.household_cash + income + ledger.spending),
        "firm_cash": (ledger.firm_cash, opening.firm_cash + ledger.revenue - ledger.payroll - ledger.distributions,
                      opening.firm_cash + ledger.revenue + ledger.payroll + ledger.distributions),
        "goods": (ledger.inventory, opening.inventory + output - ledger.sales, opening.inventory + output),
        "inventory_valuation": (stock_value - previous_value, formation + holding_gain, stock_value + previous_value),
        "wage_legs": (fsum(ledger.wages), fsum(ledger.payroll), fsum(ledger.payroll)),
        "dividend_legs": (fsum(ledger.dividend_income), fsum(ledger.distributions), fsum(ledger.distributions)),
        "spending_legs": (fsum(ledger.spending), fsum(ledger.revenue), fsum(ledger.revenue)),
        "revenue_at_prices": (ledger.revenue, prices * ledger.sales, ledger.revenue),
        "equity_bridge": (equity - opening_equity, surplus - ledger.distributions + holding_gain, equity + opening_equity),
        "consolidated_wealth": (fsum(ledger.household_cash + apply_claims(economy.ownership, equity)),
                                economy.money + fsum(stock_value), economy.money + fsum(stock_value)),
        "gdp_expenditure": (production_gdp, spending_gdp, fsum(np.abs(formation)) + fsum(ledger.spending)),
        "gdp_income": (production_gdp, income_gdp, fsum(np.abs(surplus)) + fsum(ledger.wages)),
    }
    for field in ("household_cash", "firm_cash", "inventory", "sales", "revenue"):
        assert_amounts(field, getattr(ledger, field))
    residuals = {}
    for name, (actual, expected, scale) in checks.items():
        residual = np.abs(actual - expected)
        limit = settings.atol + settings.rtol * np.maximum(np.abs(scale), np.maximum(np.abs(actual), np.abs(expected)))
        if np.any(~np.isfinite(residual)) or np.any(residual > limit):
            ids = np.flatnonzero(np.atleast_1d(residual > limit))[:8]
            raise AccountingError(f"{name} residual max {residual.max():.12g}, IDs {ids.tolist()}")
        residuals[name] = float(residual.max())
    return formation, holding_gain, surplus, production_gdp, spending_gdp, income_gdp, residuals
