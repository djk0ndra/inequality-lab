"""Catalog of equations, algorithms and symbols implemented by the headless model."""

from dataclasses import dataclass
from importlib import import_module
from inspect import getsourcelines, getsourcefile
from pathlib import Path

from .registry import parameters
from .simulation import SCHEDULE

ACTIVE = "Исполняется"
FIXED = "Фиксировано в Phase 1"
DEFERRED = "Недоступно"
BLOCKS = {
    "H": "Домохозяйства", "F": "Фирмы", "L": "Рынок труда", "G": "Рынок товаров",
    "A": "Активы и собственность", "S": "Социальная стратификация",
    "I": "Институты", "M": "Макроэкономическая агрегация", "B": "Балансы",
}
SECTIONS = {
    "question": ("Вопрос исследования", "Как начальное распределение денег и поведенческие правила влияют на занятость, выпуск и распределение богатства при фиксированных ресурсах?"),
    "environment": ("Экономическая среда", "Закрытая экономика, одно делимое благо, фиксированные население и фирмы, один период равен месяцу. Денежная масса задана при инициализации. CU — условная денежная единица."),
    "state": ("Агенты и пространство состояний", "Домохозяйства владеют деньгами и фиксированными правами на активы и распределяемую прибыль фирм. Фирмы хранят деньги и товар, публикуют цены и обновляют прогноз спроса. Казначейство не участвует в расчётах."),
    "initial": ("Начальные условия", "Стартовые запасы товара равны нулю. Денежный запас делится между домохозяйствами и фирмами. Базовые веса домохозяйств можно монотонно преобразовать под достижимый целевой Джини."),
    "variables": ("Экзогенные и эндогенные переменные", "Размер экономики, исходные атрибуты и правила заданы сценарием. Контракты, выпуск, торговля, цены и последующее распределение богатства определяются переходом и случайными выборками."),
    "parameters": ("Структурные параметры", "Реестр разделяет начальные условия, поведенческие коэффициенты, институциональные ограничения, соглашения измерения и численные настройки."),
    "equations": ("Система уравнений", "Карточки связывают математические записи с реализацией и параметрами сценария."),
    "behavior": ("Поведенческие правила", "Ожидания адаптивны, цены объявляются до торговли, склонность к потреблению задаётся одномерной кривой и постоянным индивидуальным отклонением."),
    "markets": ("Алгоритмы рынков", "Ограниченные выборки работодателей и продавцов, лотереи и нормирование при дефиците определяют фактические сделки."),
    "accounting": ("Бухгалтерские тождества", "Денежные платежи имеют две стороны. Переоценка запасов включается в изменение стоимости активов. ВВП измеряет выпуск по ценам периода."),
    "timing": ("Временная структура", "Открытие читает последний проверенный снимок. Операции внутри месяца следуют фактическому порядку планировщика. Публикация следует за бухгалтерской сверкой."),
    "measurement": ("Агрегация и измерение", "Классы и индекс концентрации вычисляются по результатам. Абсолютные пороги задаются в реальных единицах. Индекс потребительских цен использует равные веса фиксированного набора продавцов."),
    "limits": ("Предпосылки и ограничения", "Фиксированная матрица права собственности, бухгалтерская оценка запасов, конечное число раундов поиска, жёсткая ликвидность, эндогенные количественные ограничения. Физический капитал, кредит, вход и выход фирм, налоги и трансферты пока отсутствуют. Параметры условны."),
}
DYNAMICS = r"\begin{aligned}X_0&=\mathcal I(\theta,\xi_0)\\X_{t+1}&=\mathcal T_\theta(X_t,\xi_{t+1})\\Y_{t+1}&=\mathcal O_\theta(X_{t+1},F_{t+1})\end{aligned}"
DYNAMICS_NOTE = "X — состояние, θ — параметры сценария, ξ — случайные потоки PCG64, F — потоки расчётного периода, Y — наблюдения из проверенного состояния и потоков."


@dataclass(frozen=True, slots=True)
class Equation:
    id: str
    title: str
    kind: str
    latex: str
    interpretation: str
    symbols: str
    parameters: tuple[str, ...]
    source: str
    status: str = ACTIVE

    @property
    def variables(self):
        return self.symbols.split()


@dataclass(frozen=True, slots=True)
class Variable:
    symbol: str
    name: str
    interpretation: str
    kind: str
    unit: str
    domain: str
    entity: str
    timing: str


def equation(id, title, kind, latex, note, symbols, paths, source, status=ACTIVE):
    return Equation(id, title, kind, latex, note, symbols, tuple(paths.split()), source, status)


IDENTITY = "Бухгалтерское тождество"
HYPOTHESIS = "Поведенческая гипотеза"
CONSTRAINT = "Ограничение"
ALGORITHM = "Алгоритмическое правило"
STATISTIC = "Определение показателя"

EQUATIONS = (
    equation("H-01", "Индивидуальная склонность к потреблению", HYPOTHESIS,
             r"\theta_i=\operatorname{clip}_{[0,1]}(f(x_i)+\epsilon_i)",
             "Линейная интерполяция между опорными точками, постоянные значения за крайними точками. При отключении кривой используется заданная константа. Отклонение фиксируется при инициализации.",
             "propensity signal offset", "behavior.argument behavior.anchors behavior.enabled behavior.constant behavior.offset measurement.essentials", "rules:propensity"),
    equation("H-02", "Расходование накоплений", HYPOTHESIS,
             r"\ell_i=d_m\,[m_i^{\mathrm{eligible}}-b\,\bar p^{-}]_+",
             "Из накоплений расходуется заданная доля превышения денежного резерва. При отложенной зарплате остаток за вычетом ранее полученной зарплаты ограничивается снизу нулём.",
             "draw eligible price_mean", "behavior.draw_rate behavior.buffer wage_timing", "rules:cash_draw"),
    equation("H-03", "Бюджет покупок", HYPOTHESIS,
             r"b_i=\min\{m_i^{\mathrm{spend}},\,\max(g_{\min}\bar p^{-},\theta_i w_i^{\mathrm{signal}}+\ell_i)\}",
             "Бюджет ограничен доступными деньгами. Сигнал равен текущей зарплате либо зарплате предыдущего месяца при отложенной доступности. Тогда текущая зарплата уже выплачена, но не входит в доступный бюджет. Первый лаг равен нулю.",
             "budget spendable wage_signal propensity draw price_mean", "behavior.needs wage_timing", "rules:consumption_budget"),
    equation("H-04", "Инициализация денег и начального Джини", ALGORITHM,
             r"m_{i,0}=M(1-\phi)\frac{\exp(\lambda(\log x_i^0-\max\log x^0))}{\sum_k \exp(\lambda(\log x_k^0-\max\log x^0))},\quad E_0=M\phi",
             "Положительные веса случайны. Калибруется Джини денег или богатства. Для неодинаковых долей используется сетка по наклону и бисекция при пересечении цели. При одинаковых долях верхняя граница для Джини богатства равна (1−φ)(N−k)/N, где k — число равных максимальных весов. Фирменная ликвидность делится по отдельным весам.",
             "cash money weight equity", "households firms cash_per_person firm_cash_share population.weight_family population.log_spread population.uniform_low population.uniform_high population.gamma_shape population.pareto_shape population.tail_threshold population.tail_mass population.target_gini population.cash_gini_target numerical.gini_tolerance numerical.seed business.liquidity_weight.*", "state:initialize"),
    equation("F-01", "Адаптация ожиданий и план", HYPOTHESIS,
             r"e_j=(1-\rho_j)e_j^{-}+\rho_j z_j^{-},\qquad q_j^*=\operatorname{clip}_{[0,c_j]}((1+\nu)e_j-n_j^{-})",
             "В первом месяце действует начальный прогноз. В последующих месяцах фирмы учитывают первые запросы покупателей, включая неудовлетворённые. План выпуска учитывает открывающиеся запасы.",
             "forecast requests inventory planned capacity", "initial_utilization goods.stock_months business.demand_speed.*", "markets:plan"),
    equation("F-02", "Адаптация цены", HYPOTHESIS,
             r"\begin{aligned} a_j&=\operatorname{clip}_{[-1,1]}\big(((1+\nu)e_j-n_j^{-}-c_j)/c_j\big)\\ p_j^*&=(1+\mu)w_0v_j/A_j\\ p_j&=\operatorname{clip}_{[p_{\min},p_{\max}]}\exp\{\log p_j^{-}+\kappa_j a_j+\zeta_j(\log p_j^*-\log p_j^{-})\}\end{aligned}",
             "Реакция на спрос относительно мощности и на ориентир себестоимости. Ориентир использует базовую ставку фирмы до надбавки за вакансии. Первоначальная цена действует в первом месяце; цена в каждом месяце фиксирована до завершения торгов.",
             "price forecast inventory capacity productivity wage_rate", "base_price labor.wage goods.markup goods.stock_months goods.price_min goods.price_max business.capacity.* business.productivity.* business.wage_multiplier.* business.price_pressure.* business.price_cost.*", "rules:price_update"),
    equation("F-03", "Потенциальный и фактический выпуск", CONSTRAINT,
             r"L_j=\sum_{i:\,J_i=j}h_i,\quad q_j^{\mathrm{pot}}=\min(c_j,A_jL_j),\quad q_j=\min(q_j^*,q_j^{\mathrm{pot}})",
             "Труд ограничен заключёнными контрактами, выпуск ограничен планом и мощностью. Все нанятые работники получают оговорённую зарплату.",
             "effective_labor skill employer capacity productivity planned potential output wage", "business.capacity.* business.productivity.* population.skill_low population.skill_high", "rules:production"),
    equation("L-01", "Пределы вакансий и предложения зарплаты", CONSTRAINT,
             r"\begin{aligned} u_j&=w_0v_j(1+\gamma V_j^{-}/\max(1,K_j^{-})),\quad w_{ij}=u_j h_i\\ K_j^d&=\min(N,\lceil q_j^*/(A_j\bar h)\rceil),\quad K_j^m=\min(N,\lfloor m_{j}^{F,-}/(u_jh_{\max})\rfloor)\\ K_j&=\mathbf 1_{\{p_jA_j\ge u_j\}}\min(K_j^d,K_j^m)\end{aligned}",
             "Бюджетный предел использует максимальный наблюдаемый навык. Код корректирует пограничное округление вниз, если произведение рассчитанного числа мест и максимальной зарплаты превышает кассу.",
             "wage_rate wage slots demand_slots funded_slots firmcash vacancy price skill productivity planned", "households labor.wage labor.tightness_gain business.wage_multiplier.* business.productivity.* population.skill_low population.skill_high", "rules:labor_slots"),
    equation("L-02", "Найм, продление и лотерея", ALGORITHM,
             r"\begin{aligned}&\text{Voluntary exit}\ \to\ \text{funded renewal lottery}\\ &r=1,\ldots,R_L:\quad S_i\sim\mathrm{Sample}(k_L,\{j:V_j>0\})\\ &j_i=\arg\max_{j\in S_i}w_{ij},\quad w_{ij_i}\ge w_i^{\min}\\ &\text{Lottery per firm}\ \to\ J_i,\ V_j\end{aligned}",
             "Добровольный поиск освобождает прежний контракт. Кандидаты на продление проходят проверку зарплаты, лимита вакансий и лотерею. В каждом раунде оставшиеся участники подают одну заявку и могут получить только один контракт.",
             "employer vacancy wage slots", "labor.retention labor.voluntary_search labor.search labor.sample labor.rounds labor.reservation numerical.seed", "markets:hire"),
    equation("G-01", "Выбор продавца и нормирование", ALGORITHM,
             r"\begin{aligned}j_i&=\arg\max_{j\in S_i}\{g_{ij}-\beta\log(p_j/p_0)\},\quad g_{ij}\sim\mathrm{Gumbel}(0,1)\\ r_{ij}&=b_i^{\mathrm{rem}}/p_j,\qquad s_{ij}=r_{ij}\min(1,n_j^{\mathrm{avail}}/\textstyle\sum_i r_{ij})\end{aligned}",
             "Первый раунд включает продавцов без товара. Затем выборка включает продавцов с остатком выше допуска. При положительном спросе применяется пропорциональное нормирование, платежи ограничены кассой. Остаток бюджета переносится только внутри текущего месяца поиска.",
             "budget price inventory requests sold spending", "goods.price_sensitivity goods.sample goods.rounds base_price numerical.atol numerical.seed", "markets:shop"),
    equation("A-01", "Кассовый предел дивидендов", HYPOTHESIS,
             r"D_j=\min\{d_j\min([\pi_j]_+,[R_j-W_j]_+),[m_j^{F,*}-B_j]_+\}",
             "Дивиденды ограничены положительными прибылью и кассовой маржой, а также свободной ликвидностью после продаж. При вычислении выплаты прибыль записана как p_j q_j − W_j. Положительная нереализованная переоценка в выплату не входит.",
             "dividend surplus revenue payroll firmcash", "business.payout.* business.reserve.*", "rules:dividend"),
    equation("A-02", "Балансовое и скорректированное богатство", STATISTIC,
             r"\begin{aligned}E_j&=m_j^F+p_j n_j,\quad b_i^{B}=m_i+\sum_j a_{ij}E_j\\ E_j^a&=m_j^F+\alpha\min(p_j,p_0)n_j,\quad b_i^a=m_i+\sum_j a_{ij}E_j^a\end{aligned}",
             "Денежное богатство равно кассе. Балансовое добавляет доли в фирмах; альтернативная оценка меняет только аналитическую стоимость запасов. Доли являются правами на чистые активы и распределяемые выплаты. Оценка актива по балансу сохраняется, рыночных котировок долей нет.",
             "cash firmcash inventory price equity share wealth adjusted dividend", "households measurement.stock_haircut base_price", "simulation:observe"),
    equation("A-03", "Фиксированная матрица долей и распределение выплат", IDENTITY,
             r"A=(a_{ij})\in\mathbb{R}_+^{N\times F},\quad \sum_i a_{ij}=1,\quad d_i=\sum_j a_{ij}D_j,\quad y_i=w_i+d_i",
             "Каждая фирма полностью принадлежит домохозяйствам. Столбцы нормированы при инициализации и сохраняются во времени. Общий вектор долей хранится один раз. Разные составы владельцев хранятся как разреженные столбцы.",
             "share ownership_matrix equity dividend wage total_income", "ownership.family ownership.owner_fraction ownership.min_owners ownership.max_owners ownership.concentration ownership.log_spread ownership.pareto_shape ownership.entries", "ownership:apply_claims"),
    equation("A-04", "Концентрация прав и зависимость от ликвидности", STATISTIC,
             r"H_j^A=\sum_i a_{ij}^2,\quad k_j=\#\{i:a_{ij}>0\},\quad v_i=\sum_j a_{ij}E_j,\quad \rho_s=\operatorname{corr}(\operatorname{rank}m_i,\operatorname{rank}v_i)",
             "HHI и число владельцев относятся к каждой фирме. Джини стоимости долей измеряется по v_i у домохозяйств. Для сгенерированных портфелей цель Спирмена ищется перестановкой строк и проверяется после денежной калибровки. При постоянном ряде корреляция отсутствует. Явные пользовательские строки сохраняют идентификаторы.",
             "share claim_value ownership_hhi cash rank correlation", "ownership.rank_target ownership.rank_tolerance", "ownership:rank_correlation"),
    equation("A-05", "Композиция фиксированного индивидуального богатства", CONSTRAINT,
             r"m_{i,0}=b_{i,0}^*-\sum_j a_{ij}E_{j,0}\ge0,\qquad \sum_i m_{i,0}=M-\sum_j E_{j,0}",
             "Вариант меняет структуру активов с сохранением богатства каждого домохозяйства. Допустимость проверяется по неотрицательности кассы и общему денежному запасу. Портфель не переходит автоматически между владельцами после открытия.",
             "wealth cash money claim_value", "population.fixed_book_wealth", "state:_fixed_wealth_cash"),
    equation("S-01", "Относительные и абсолютные классы", STATISTIC,
             r"r_i=\frac{\#\{k:x_k<x_i\}+\tfrac12\#\{k:x_k=x_i\}}{N},\quad g_i^{rel}=\#\{a_\ell:a_\ell\le r_i\},\quad g_i^{abs}=\#\{b_\ell:b_\ell\le x_i\}",
             "Абсолютные пороги применяются к выбранной реальной величине либо месяцам ликвидности, относительные к рангам с общей серединой для совпадающих значений. Классы не входят в переход экономики.",
             "signal rank class", "measurement.classes.measure measurement.classes.labels measurement.classes.percentiles measurement.classes.thresholds measurement.essentials", "analytics:class_labels"),
    equation("S-02", "Джини и нормированная кривая Лоренца", STATISTIC,
             r"G(x)=\frac{\sum_{i=1}^{N}(2i-N-1)x_{(i)}}{N\sum_i x_i},\qquad L(k/N)=\frac{\sum_{i\le k}x_{(i)}}{\sum_i x_i}",
             "Деньги, доход и две оценки богатства измеряются раздельно. Все нули дают отсутствующее значение. Нулевые наблюдения входят в ненулевые распределения.",
             "gini lorenz signal", "", "analytics:gini"),
    equation("M-01", "ВВП в ценах периода и базового месяца", IDENTITY,
             r"Y_t=\sum_j p_j q_j=C_t+\sum_j p_j(q_j-s_j)=\sum_j(W_j+\pi_j),\qquad Y_t^{r}=p_0\sum_jq_j",
             "Запасы входящего и исходящего выпуска оцениваются по текущей цене фирмы. Дивиденды и переоценка исключены из выпуска. При смене p₀ между сценариями сравнивайте физический выпуск или используйте общую цену.",
             "gdp real_gdp output sold price spending payroll surplus", "base_price", "accounting:reconcile"),
    equation("M-02", "Индекс цен и инфляция", STATISTIC,
             r"\mathrm{CPI}_t=\bar p_t/p_0=\frac{\sum_j p_{jt}}{F p_0},\qquad \mathrm{infl}_t=\mathrm{CPI}_t/\mathrm{CPI}_{t-1}-1",
             "Фиксированная корзина одинаково взвешивает предложения продавцов, включая продавцов без товара. Инфляция первого месяца отсутствует. Темп реального роста отсутствует без положительного предыдущего ВВП.",
             "price price_mean cpi inflation real_gdp", "firms base_price", "simulation:step"),
    equation("M-03", "Концентрация продаж и занятость", STATISTIC,
             r"\mathrm{HHI}=\sum_j (R_j/\sum_k R_k)^2,\quad \mathrm{CR4}=\sum_{j\in\mathrm{Top4}}R_j/\sum_k R_k,\quad U=1-\#\{i:J_i\ge0\}/N",
             "Концентрация отсутствует без продаж. В числе незанятых учитываются и те, кто не искал работу. Категории размера используют число занятых на закрытии месяца.",
             "revenue hhi employer unemployment class", "measurement.size_cuts households", "analytics:concentration"),
    equation("I-01", "Границы институциональной модели", CONSTRAINT,
             r"m_t^G=0,\qquad K_t^{\mathrm{physical}}=0",
             "Казначейство не выполняет операций. Физический капитал не входит в пространство состояний. Условия обозначают границы действующей модели.",
             "treasury", "", "state:initialize", FIXED),
    equation("B-01", "Закрытие денежных и товарных счетов", IDENTITY,
             r"\begin{aligned}M&=\sum_i m_i+\sum_j m_j^F\\ n_j&=n_j^{-}+q_j-s_j\\ \Delta m_i&=w_i+D_i-C_i,\quad \Delta m_j^F=R_j-W_j-D_j\end{aligned}",
             "Касса и запасы неотрицательны. Атомарные платежи имеют две стороны, остатки сверяются по отдельным агентам и в агрегате. Неуспешный месяц не публикуется.",
             "money cash firmcash inventory output sold wage dividend spending revenue payroll", "numerical.atol numerical.rtol", "accounting:reconcile"),
    equation("B-02", "Удержанная прибыль и переоценка", IDENTITY,
             r"\begin{aligned}H_j&=(p_j-p_j^{-})n_j^{-},\quad \pi_j=R_j+p_j(q_j-s_j)-W_j\\ \Delta E_j&=(\pi_j-D_j)+H_j,\qquad \Delta b_i^B=w_i+D_i-C_i+\sum_j a_{ij}\Delta E_j\end{aligned}",
             "Удержанная прибыль и переоценка составляют изменение долей. Они раскрывают его состав и не прибавляются к нему повторно. Это балансовое разложение уровня богатства.",
             "holding equity surplus dividend wealth price inventory revenue output sold payroll wage spending share", "numerical.atol numerical.rtol", "accounting:reconcile"),
    equation("B-03", "Случайные потоки и запись наблюдений", ALGORITHM,
             r"\xi_{c,t,r}=\mathrm{PCG64}(\mathrm{SeedSequence}(\mathrm{seed};c,t,r)),\quad Y_{t+1}=\mathcal O_\theta(X_{t+1},F_{t+1})",
             "Независимые каналы используют стабильные номера механизма, месяца и раунда. Интервал записи определяет доступные индивидуальные снимки. Агрегаты доступны для каждого проверенного месяца.",
             "randomness", "schema_version months numerical.seed numerical.snapshot_every", "randomness:rng"),
)

INDEX = {eq.id: eq for eq in EQUATIONS}

# Compact names are registry keys. Display symbols need not be unique across blocks.
_RAW = [
    ("cash", "m_i", "Касса домохозяйства", "Ликвидные деньги", "state", "CU", "≥0", "H", "граница"),
    ("firmcash", "m_j^F", "Касса фирмы", "Наём из открывающей кассы, дивиденды из кассы после продаж", "state", "CU", "≥0", "F", "граница / внутри"),
    ("inventory", "n_j", "Запас", "Нереализованный товар", "state", "товар", "≥0", "F", "граница / внутри"),
    ("price", "p_j", "Цена", "Объявленная цена фирмы текущего месяца", "state", "CU/товар", "положительный диапазон сценария", "F", "внутри → закрытие"),
    ("forecast", "e_j", "Прогноз", "Ожидание первых заявок следующего рынка", "state", "товар/мес.", "≥0", "F", "открытие / план"),
    ("employer", "J_i", "Работодатель", "ID фирмы или −1 вне занятости", "state", "ID", "{−1, 0,…, F−1}", "H", "рынок труда"),
    ("money", "M", "Денежная масса", "Сумма исходной кассы секторов", "initial", "CU", "≥0", "Экономика", "инициализация"),
    ("weight", "x_i^0", "Исходный вес", "Положительная величина для распределения кассы", "exogenous", "вес", ">0", "H", "инициализация"),
    ("share", "a_{ij}", "Доля", "Фиксированное право на чистые активы и выплату", "state", "доля", "[0,1], сумма столбца 1", "H × F", "всегда"),
    ("ownership_matrix", "A", "Матрица собственности", "Доли N домохозяйств в F фирмах", "state", "доля", "N×F, нормированные столбцы", "H × F", "инициализация"),
    ("claim_value", "v_i", "Стоимость долевой собственности", "Сумма балансовых долей фирмы", "observation", "CU", "≥0", "H", "граница"),
    ("ownership_hhi", "H_j^A, k_j", "Концентрация прав и число владельцев", "Сумма квадратов долей и число положительных долей", "observation", "доля и человек", "(0,1], 1…N", "F", "граница"),
    ("correlation", "ρ_s", "Ранговая корреляция Спирмена", "Связь начальной кассы и стоимости долей", "observation", "корреляция", "[−1,1] или н/д", "H", "инициализация"),
    ("total_income", "y_i", "Совокупный доход", "Зарплата и денежный дивиденд", "flow", "CU/мес.", "≥0", "H", "закрытие"),
    ("skill", "h_i", "Эффективность труда", "Постоянная неоднородность работников", "exogenous", "эфф. труда", ">0", "H", "инициализация"),
    ("capacity", "c_j", "Мощность", "Физический месячный потолок", "exogenous", "товар/мес.", ">0", "F", "инициализация"),
    ("productivity", "A_j", "Производительность фирмы", "Товар на единицу эффективного труда", "exogenous", "товар/эфф. мес.", ">0", "F", "инициализация"),
    ("offset", "ε_i", "Отклонение", "Постоянное отклонение склонности", "exogenous", "доля", "симметричный интервал", "H", "инициализация"),
    ("propensity", "θ_i", "Склонность к потреблению", "Коэффициент при зарплатном сигнале", "observation", "доля", "[0,1]", "H", "перед рынком товаров"),
    ("signal", "x_i", "Аргумент / уровень", "Ранг, реальное богатство, лаг дохода либо ликвидность в зависимости от правила", "observation", "доля / базовые CU / месяцы", "≥0", "H", "открытие / измерение"),
    ("price_mean", "p̄", "Средняя цена", "Среднее по фиксированному набору фирм", "observation", "CU/товар", ">0", "Экономика", "граница"),
    ("eligible", "m_i^eligible", "База для изъятия", "Часть сбережений, на которую применяется резерв", "observation", "CU", "≥0", "H", "до торговли"),
    ("spendable", "m_i^spend", "Доступная касса", "Потолок потребительского бюджета", "observation", "CU", "≥0", "H", "до торговли"),
    ("wage_signal", "w_i^signal", "Зарплатный сигнал", "Текущая или прошлая зарплата по варианту тайминга", "observation", "CU/мес.", "≥0", "H", "до торговли"),
    ("draw", "ℓ_i", "Изъятие из накоплений", "Компонент желаемого бюджета", "flow", "CU/мес.", "≥0", "H", "до торговли"),
    ("budget", "b_i", "Бюджет", "Верхняя граница платежей", "observation", "CU/мес.", "≥0", "H", "рынок товаров"),
    ("wage", "w_i", "Зарплата", "Начисленный и выплаченный доход", "flow", "CU/мес.", "≥0", "H", "внутри"),
    ("wage_rate", "u_j", "Ставка", "Зарплата за эффективную единицу", "observation", "CU/эфф. мес.", ">0", "F", "план"),
    ("effective_labor", "L_j", "Эффективный труд", "Сумма эффективностей работников", "observation", "эфф. труда", "≥0", "F", "рынок труда"),
    ("planned", "q*_j", "План выпуска", "Цель за вычетом запаса с пределом мощности", "observation", "товар/мес.", "[0,c_j]", "F", "план"),
    ("potential", "q^pot_j", "Потенциальный выпуск", "Мощность с учётом фактических работников", "observation", "товар/мес.", "[0,c_j]", "F", "после найма"),
    ("output", "q_j", "Выпуск", "Фактически произведённый товар", "flow", "товар/мес.", "[0,c_j]", "F", "внутри"),
    ("requests", "z_j, r_ij", "Запросы", "Запрошенные количества, первые запросы сохраняются отдельно", "observation", "товар", "≥0", "H × F", "рынок товаров"),
    ("sold", "s_j, s_ij", "Продажи", "Переданное количество", "flow", "товар/мес.", "≥0", "F", "рынок товаров"),
    ("spending", "C_i, C", "Потребление", "Денежные платежи за товар", "flow", "CU/мес.", "≥0", "H / экономика", "рынок товаров"),
    ("slots", "K_j", "Вакансии", "Финансируемые места, разрешённые ценовым условием", "observation", "место", "0…N", "F", "план"),
    ("funded_slots", "K_j^m", "Лимит кассы", "Число полностью покрытых максимальных зарплат", "observation", "место", "0…N", "F", "план"),
    ("demand_slots", "K_j^d", "Нужные места", "Целевой найм при прогнозе выпуска", "observation", "место", "0…N", "F", "план"),
    ("vacancy", "V_j", "Свободные места", "Места после раундов matching", "observation", "место", "0…K_j", "F", "внутри → закрытие"),
    ("revenue", "R_j", "Выручка", "Полученная от покупателей касса", "flow", "CU/мес.", "≥0", "F", "рынок товаров"),
    ("payroll", "W_j", "Фонд зарплаты", "Сумма выплаченных зарплат", "flow", "CU/мес.", "≥0", "F", "внутри"),
    ("surplus", "π_j", "Операционная прибыль", "Выручка плюс образование запасов минус зарплаты", "flow", "CU/мес.", "вещественные", "F", "после рынка"),
    ("dividend", "D_j, D_i", "Дивиденды", "Выплата фирмы и полученная доля домохозяйства", "flow", "CU/мес.", "≥0", "H / F", "после торгов"),
    ("equity", "E_j", "Капитал по балансу", "Касса и готовый товар", "observation", "CU", "≥0", "F", "граница"),
    ("wealth", "b_i^B", "Балансовое богатство", "Касса и балансовые доли", "observation", "CU", "≥0", "H", "закрытие"),
    ("adjusted", "b_i^a", "Скорректированное богатство", "Альтернативная оценка складского актива", "observation", "CU", "≥0", "H", "закрытие"),
    ("holding", "H_j", "Переоценка", "Изменение стоимости открывающего запаса", "flow", "CU/мес.", "вещественные", "F", "закрытие"),
    ("cpi", "CPI", "Индекс цен", "Цена фиксированной корзины относительно базы", "observation", "индекс", ">0", "Экономика", "закрытие"),
    ("inflation", "infl", "Инфляция", "Относительное изменение CPI", "observation", "доля/мес.", ">−1 или н/д", "Экономика", "закрытие"),
    ("rank", "r_i", "Серединный ранг", "Доля ниже плюс половина совпадающих", "observation", "доля", "[0,1]", "H", "измерение"),
    ("class", "g_i", "Аналитический класс", "Номер интервала в заданной классификации", "observation", "категория", "0…число категорий−1", "H / F", "закрытие"),
    ("gini", "G", "Джини", "Неравенство неотрицательной величины", "observation", "доля", "[0,1] или н/д", "Экономика", "измерение"),
    ("lorenz", "L", "Лоренц", "Накопленные доли отсортированных наблюдений", "observation", "доля", "[0,1] или н/д", "Экономика", "измерение"),
    ("gdp", "Y", "Номинальный ВВП", "Выпуск по текущим ценам", "observation", "CU/мес.", "≥0", "Экономика", "закрытие"),
    ("real_gdp", "Y^r", "Реальный ВВП", "Выпуск по общей цене базы", "observation", "базовые CU/мес.", "≥0", "Экономика", "закрытие"),
    ("hhi", "HHI, CR4", "Концентрация", "Сумма квадратов долей и доля четырёх крупнейших", "observation", "доля", "(0,1] или н/д", "Экономика", "закрытие"),
    ("unemployment", "U", "Безработица", "Доля населения без контракта", "observation", "доля", "[0,1]", "Экономика", "закрытие"),
    ("treasury", "m^G", "Казначейство", "Касса отключённого сектора", "state", "CU", "{0}", "G", "весь горизонт"),
    ("randomness", "ξ", "Случайный поток", "Разделённые потоки для перехода и инициализации", "exogenous", "выборка", "по распределению", "Механизм", "открытие / внутри"),
]
VARIABLES = {key: Variable(*row) for key, *row in _RAW}
TYPES = {
    "state": "Переменная состояния", "flow": "Эндогенный поток", "observation": "Эндогенное наблюдение",
    "exogenous": "Экзогенная переменная", "initial": "Начальные условия",
    "Initial conditions": "Параметр начальных условий", "Behavioral coefficients": "Структурный параметр",
    "Institutional restrictions": "Структурное ограничение", "Measurement conventions": "Параметр измерения",
    "Numerical settings": "Численная настройка",
}
PARAMETERS = {p["path"]: p for p in parameters()}
MECHANISMS = {
    eq.id: {"block": eq.id[0], "type": eq.kind, "status": eq.status}
    for eq in EQUATIONS
}
UNAVAILABLE = {
    "I-TAX": ("Налоги и трансферты", "Phase 4", DEFERRED),
    "A-EQUITY": ("Эмиссия и торговля долями", "не входят в v0.2.0", DEFERRED),
    "F-CAPITAL": ("Физический капитал, вход и выход фирм", "Phase 2", DEFERRED),
    "S-HISTORY": ("Динамика человеческого капитала и полная история мобильности", "Phase 3", DEFERRED),
}


def paths_for(equation):
    return tuple(path for pattern in equation.parameters for path in PARAMETERS
                 if pattern == path or pattern.endswith(".*") and path.startswith(pattern[:-1]))


def equations_for(path):
    return tuple(eq.id for eq in EQUATIONS if path in paths_for(eq))


def source_ref(eq):
    module, name = eq.source.split(":")
    function = getattr(import_module(f".{module}", package=__package__), name)
    path = Path(getsourcefile(function))
    lines, first = getsourcelines(function)
    return f"src/inequality_lab/{path.name}", first, "".join(lines)


def dictionary(include_params=True):
    rows = []
    for key, item in VARIABLES.items():
        references = ", ".join(eq.id for eq in EQUATIONS if key in eq.variables)
        rows.append((item.symbol, item.name, item.interpretation, TYPES[item.kind], item.unit, item.domain,
                     item.entity, item.timing, references))
    if include_params:
        for path, p in PARAMETERS.items():
            rows.append((p["symbol"], path, p["name"], TYPES[p["category"]], p["unit"], p["domain"],
                         p["section"], "сценарий", ", ".join(equations_for(path))))
    return rows


def timeline():
    return tuple((i, stage.value, title, code) for i, (stage, (title, code)) in enumerate(
        ((stage, item) for stage, items in SCHEDULE.items() for item in items), 1))
