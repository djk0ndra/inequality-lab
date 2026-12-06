"""Arithmetic acceptance examples only. No simulator or production helpers."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ACCOUNTS = (ROOT / "docs/ACCOUNTING.md").read_text(encoding="utf-8")


def table(header):
    """Read a documented matrix so a sign error in the text fails the check."""
    lines = ACCOUNTS.split("| " + header + " |", 1)[1].splitlines()[2:]
    rows = {}
    for line in lines:
        if not line.startswith("|"):
            break
        label, *cells = [cell.strip() for cell in line.strip("|").split("|")]
        assert label not in rows
        rows[label] = cells
    return rows


def amount(cell, values):
    if cell == "0":
        return 0
    tokens = re.findall(r"([+−])([ΔA-Za-z_]+)", cell.replace(" ", ""))
    assert "".join(sign + key for sign, key in tokens) == cell.replace(" ", "")
    return sum(values[key] * (1 if sign == "+" else -1) for sign, key in tokens)


def test_cash_matrix_each_payment_has_both_legs():
    rows = table("Payment")
    # Expected sector changes for one CU of each transaction, in H, F, G order.
    effects = {
        "W": (1, -1, 0),
        "C": (-1, 1, 0),
        "D": (1, -1, 0),
        "T_H": (-1, 0, 1),
        "T_F": (0, -1, 1),
        "B": (1, 0, -1),
        "G_p": (0, 1, -1),
        "U": (-1, 1, 0),
        "L": (1, -1, 0),
        "X": (0, 0, 0),
        "I": (0, 0, 0),
    }
    assert len(rows) == len(effects)
    for active, expected in effects.items():
        values = {key: int(key == active) for key in effects}
        legs = []
        for row in rows.values():
            assert len(row) == 4 and row[-1] == "0"
            changes = [amount(cell, values) for cell in row[:3]]
            assert sum(changes) == 0
            legs.append(changes)
        assert tuple(map(sum, zip(*legs, strict=True))) == expected
    assert rows["Secondary equity"][0] == "+X − X"
    assert rows["Interfirm equipment purchases"][1] == "+I − I"


@pytest.mark.parametrize("active", ["W", "C", "D", "J"])
def test_current_and_accumulation_accounts_balance_for_each_basis_flow(active):
    values = {key: int(key == active) for key in ["W", "C", "D", "J"]}
    household_cash = values["W"] + values["D"] - values["C"]
    values.update(
        S_H=household_cash,
        S_F=values["J"] - household_cash,
        ΔM_H=household_cash,
        ΔM_F=-household_cash,
    )
    rows = table("Flow")
    assert len(rows) == 7
    matrix = [[amount(cell, values) for cell in row] for row in rows.values()]
    assert all(len(row) == 4 and sum(row) == 0 for row in matrix)
    assert [sum(col) for col in zip(*matrix, strict=True)] == [0] * 4


def test_worked_month_from_individual_cash_legs():
    # Two owners with 2/3 and 1/3 claims. Only the first earns wages.
    owners = [30 + 12 - 10 + 2, 30 - 8 + 1]
    firm = 40 - 12 + 10 + 8 - 2 - 1
    assert (sum(owners), firm, sum(owners) + firm) == (57, 43, 100)
    inventory = 2 + 4 - 3
    formation = 6 * (inventory - 2)
    gain = (6 - 5) * 2
    surplus = 18 + formation - 12
    assert (inventory, formation, gain, surplus) == (3, 6, 2, 12)
    assert 6 * 4 == 18 + formation == 12 + surplus == 24
    equity = firm + 6 * inventory
    assert equity == 50 + surplus - 3 + gain == 61
    assert sum(owners) + equity == 118
    assert (sum(owners) - 60, surplus - 3) == (-3, 9)


@pytest.mark.parametrize(
    "opening,old_price,price,output,sales,wages,gdp,gain",
    [
        (2, 5, 8, 0, 0, 0, 0, 6),  # Pure repricing.
        (2, 5, 6, 0, 2, 0, 0, 2),  # Sell old stock.
        (0, 5, 6, 4, 0, 12, 24, 0),  # All new output stored.
        (2, 8, 5, 1, 2, 9, 5, -6),  # Loss and markdown.
    ],
)
def test_inventory_bridge(opening, old_price, price, output, sales, wages, gdp, gain):
    closing = opening + output - sales
    formation = price * (closing - opening)
    revenue = price * sales
    assert closing >= 0
    assert price * closing - old_price * opening == formation + gain
    surplus = revenue + formation - wages
    assert price * output == revenue + formation == wages + surplus == gdp


def test_equal_claims_limit_by_pairwise_differences():
    # Four people share firm equity of 40. One holds all 360 cash units.
    wealth = [10, 10, 10, 370]
    differences = sum(abs(a - b) for a in wealth for b in wealth)
    assert differences / (2 * len(wealth) * sum(wealth)) == pytest.approx(0.9 * 3 / 4)
    assert 0.9 * 999 / 1000 == pytest.approx(0.8991)


def test_internal_document_links_resolve():
    for path in [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]:
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if "://" not in target:
                assert (path.parent / target.split("#")[0]).is_file(), (path, target)
