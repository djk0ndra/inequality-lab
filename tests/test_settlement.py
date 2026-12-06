from dataclasses import replace

import numpy as np
import pytest

from inequality_lab.accounting import AccountingError, Ledger, reconcile
from inequality_lab.config import Scenario
from inequality_lab.markets import hire, plan, shop
from inequality_lab.state import initialize, seal


def worked_opening():
    scenario = Scenario(households=2, firms=1, cash_per_person=50, population={"target_gini": None})
    economy, opening, _ = initialize(scenario)
    economy = seal(replace(economy, ownership=np.array([2 / 3, 1 / 3])))
    opening = seal(replace(opening, household_cash=np.array([30., 30.]), firm_cash=np.array([40.]),
                           inventory=np.array([2.]), prices=np.array([5.])))
    return economy, opening


def test_worked_accounts_through_settlement():
    economy, opening = worked_opening()
    ledger = Ledger.open(opening)
    ledger.payroll_and_output(np.array([0]), np.array([0]), np.array([12.]), np.array([4.]))
    ledger.goods(0, np.array([0, 1]), np.array([0, 0]), np.array([10 / 6, 8 / 6]), np.array([6.]))
    ledger.dividends(np.array([3.]), economy.ownership, 1e-9, 1e-12)
    formation, gain, surplus, prod, exp, inc, residuals = reconcile(
        economy, opening, ledger, np.array([6.]), np.array([4.]))
    assert [formation.item(), gain.item(), surplus.item(), prod, exp, inc] == pytest.approx(
        [6, 2, 12, 24, 24, 24])
    assert ledger.household_cash.tolist() == pytest.approx([34., 23.])
    assert ledger.firm_cash.item() == 43.
    assert max(residuals.values()) < 1e-10


def test_invalid_postings_are_atomic():
    economy, opening = worked_opening()
    ledger = Ledger.open(opening)
    with pytest.raises(AccountingError, match="overdraft"):
        ledger.payroll_and_output(np.array([0, 1]), np.array([0, 0]), np.array([25., 25.]), np.array([10.]))
    assert np.array_equal(ledger.inventory, opening.inventory)
    assert np.array_equal(ledger.household_cash, opening.household_cash)
    with pytest.raises(AccountingError, match="stock"):
        ledger.goods(0, np.array([0, 1]), np.array([0, 0]), np.array([1., 1.1]), np.array([6.]))
    assert not ledger.posted
    assert np.array_equal(ledger.firm_cash, opening.firm_cash)
    ledger.goods(0, np.array([0]), np.array([0]), np.array([1.]), np.array([6.]))
    with pytest.raises(AccountingError, match="duplicate"):
        ledger.goods(0, np.array([0]), np.array([0]), np.array([1.]), np.array([6.]))
    with pytest.raises(AccountingError, match="equity fractions"):
        ledger.dividends(np.array([3.]), np.array([.1, .2]), 1e-9, 1e-12)
    assert ledger.inventory.item() == 1. and ledger.firm_cash.item() == 46.


def test_rationing_and_unspent_cash():
    economy, opening = worked_opening()
    ledger = Ledger.open(opening)
    ledger.inventory[:] = 1
    requests, _, _, left = shop(economy, 1, np.array([6.]), np.array([6., 6.]), ledger)
    assert requests.item() == 2
    assert ledger.inventory.item() == 0
    assert left.tolist() == [3, 3]
    assert ledger.spending.tolist() == [3, 3]


def test_renewals_respect_slots_and_payroll():
    scenario = Scenario(households=8, firms=1, population={"target_gini": 0, "skill_low": 1, "skill_high": 1},
                        labor={"retention": 1}, cash_per_person=25)
    economy, opening, _ = initialize(scenario)
    state = seal(replace(opening, employer=np.zeros(8, dtype=int)))
    plans = plan(economy, state)
    hires = hire(economy, state, plans)
    assert plans.slots.tolist() == [2]
    assert hires.renewals == 2 and hires.layoffs == 6
    assert len(np.unique(hires.employees)) == 2
    assert hires.wages.sum() <= state.firm_cash.item()
