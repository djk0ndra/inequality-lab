"""Controlled Phase 2A inputs with explicit treatment and reproducible controls."""

from .config import Ownership, Scenario
from .scenarios import paired
from .ownership import apply_claims
from .state import initialize

LIQUIDITY = "Сбережения при фиксированных долях"
OWNERSHIP = "Равная и концентрированная собственность"
DEPENDENCE = "Связь сбережений и собственности"
COMPOSITION = "Состав богатства при неизменном богатстве каждого"
OWNERSHIP_DESIGNS = (LIQUIDITY, OWNERSHIP, DEPENDENCE, COMPOSITION)
ARM_NAMES = {
    LIQUIDITY: ("Низкий Джини денег", "Высокий Джини денег"),
    OWNERSHIP: ("Равная", "Концентрированная"),
    DEPENDENCE: ("Отрицательная связь", "Положительная связь"),
    COMPOSITION: ("Контроль", "Изменённый состав"),
}
DESIGN_NOTES = {
    LIQUIDITY: "Меняется только целевой Джини денег. Начальная матрица долей, денежный запас, касса фирм и поведение общие.",
    OWNERSHIP: "Меняются семейство, пул и веса долей. Распределение денег и его конкретная реализация общие.",
    DEPENDENCE: "Переставляются портфели между домохозяйствами. Начальная касса и распределения долей внутри фирм общие. Меняется связь денег и стоимости долей.",
    COMPOSITION: "Богатство каждого ID зафиксировано. Деньги выводятся как разность богатства и стоимости долей. Касса фирм и ресурсы общие.",
}


def match_individual_wealth(baseline: Scenario, treatment: Ownership):
    """Keep each agent's realized opening book wealth, with funded cash residuals."""
    a, start, _ = initialize(baseline)
    totals = start.household_cash + apply_claims(a.ownership, start.firm_cash)
    common = baseline.model_dump(mode="json")
    common["population"].update(target_gini=None, cash_gini_target=None, fixed_book_wealth=totals.tolist())
    reference = Scenario.model_validate(common)
    candidate = Scenario.model_validate(common | {"ownership": treatment.model_dump(mode="json")})
    initialize(reference)
    initialize(candidate)
    return {"Контроль": reference, "Изменённый состав": candidate}


def ownership_design(name, seed=42):
    book = {
        "population": {"target_gini": None, "cash_gini_target": .45},
        "numerical": {"seed": seed},
    }
    base = Scenario(**book)
    concentrated = {"ownership.family": "concentrated", "ownership.owner_fraction": .25,
                    "ownership.concentration": 1.4}
    if name == LIQUIDITY:
        shared = paired(base, {"Подготовка": concentrated}, frozenset(concentrated))["Подготовка"]
        arms = {"Низкий Джини денег": {"population.cash_gini_target": .20},
                "Высокий Джини денег": {"population.cash_gini_target": .70}}
        return paired(shared, arms, frozenset({"population.cash_gini_target"}))
    if name == OWNERSHIP:
        return paired(base, {"Равная": {}, "Концентрированная": concentrated}, frozenset(concentrated))
    if name == DEPENDENCE:
        common = paired(base, {"Подготовка": concentrated}, frozenset(concentrated))["Подготовка"]
        return paired(common, {"Отрицательная связь": {"ownership.rank_target": -.5},
                               "Положительная связь": {"ownership.rank_target": .5}},
                      frozenset({"ownership.rank_target"}))
    if name == COMPOSITION:
        reference = Scenario(firm_cash_share=.05, numerical={"seed": seed}, population={"target_gini": 0.})
        treatment = Ownership(family="concentrated", owner_fraction=.55, concentration=.4)
        return match_individual_wealth(reference, treatment)
    raise KeyError(name)
