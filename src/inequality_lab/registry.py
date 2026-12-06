"""Enumerate the live schema for documentation and future configuration clients."""

import json

from .config import BEHAVIOR, INITIAL, LIMIT, MEASURE, NUMERIC, Frozen, Profile, Scenario

DEFERRED = (
    ("Social Mobility", "Longitudinal mobility controls", "Phase 3"),
    ("Institutions & Policy", "Taxes, public purchases and transfers", "Phase 4"),
    ("Business Configuration", "Entry, exit, installed capital and equity markets", "Phase 2"),
    ("Business Configuration", "Behavioral profiles by firm size", "Phase 2"),
)
SECTIONS = {
    "population": ("Population & Initial Distributions", INITIAL),
    "ownership": ("Ownership Structure", INITIAL),
    "business": ("Business Configuration", INITIAL),
    "behavior": ("Behavioral Functions", BEHAVIOR),
    "labor": ("Labor & Goods Markets", BEHAVIOR),
    "goods": ("Labor & Goods Markets", BEHAVIOR),
    "measurement": ("Social Stratification", MEASURE),
    "numerical": ("Numerical & Advanced Settings", NUMERIC),
}
ECONOMY_CATEGORIES = {
    "schema_version": NUMERIC, "households": INITIAL, "firms": INITIAL, "months": NUMERIC,
    "cash_per_person": INITIAL, "firm_cash_share": INITIAL,
    "base_price": INITIAL, "initial_utilization": INITIAL, "wage_timing": LIMIT,
}


def _domain(schema):
    if "const" in schema:
        return str(schema["const"])
    candidates = schema.get("anyOf", [schema])
    domains = []
    for item in candidates:
        if "enum" in item:
            domains.append(", ".join(item["enum"]))
        elif "minimum" in item or "maximum" in item or "exclusiveMinimum" in item or "exclusiveMaximum" in item:
            lo = item.get("minimum", item.get("exclusiveMinimum", "−∞"))
            hi = item.get("maximum", item.get("exclusiveMaximum", "∞"))
            domains.append(f"{'[' if 'minimum' in item else '('}{lo}, {hi}{']' if 'maximum' in item else ')'}")
        else:
            domains.append(item.get("type", "validated value"))
    return " or ".join(domains)


def parameters():
    """Yield parameter leaf descriptions with the effective defaults."""
    def visit(model, path=(), profile_context=None):
        schema = type(model).model_json_schema()["properties"]
        for name, field in type(model).model_fields.items():
            value = getattr(model, name)
            path_now = (*path, name)
            metadata = field.json_schema_extra or {}
            if isinstance(value, Frozen):
                context = (field.description, metadata.get("unit"), metadata.get("rule")) if isinstance(value, Profile) else profile_context
                yield from visit(value, path_now, context)
                continue
            section, category = SECTIONS.get(path_now[0], ("Economy Configuration", ECONOMY_CATEGORIES.get(name, INITIAL)))
            if path_now == ("labor", "reservation") or path_now[:1] == ("goods",) and name in ("price_min", "price_max"):
                category = LIMIT
            if path_now[0] in ("labor", "goods") and name in ("sample", "rounds"):
                category = NUMERIC
            if path_now[:1] == ("measurement",) and name == "essentials":
                section = "Social Stratification"
            meaning, unit, rule = field.description, metadata["unit"], metadata["rule"]
            if profile_context:
                concept, attribute_unit, application = profile_context
                meaning = f"{concept}. {meaning}"
                if unit == "attribute unit":
                    unit = attribute_unit
                rule = f"{rule}. {application}"
            domain = _domain(schema[name])
            if profile_context and name in ("center", "low", "high"):
                attribute = path_now[1]
                lower = "0.000001" if attribute in ("capacity", "productivity", "wage_multiplier") else "0"
                maximum = "1" if attribute in ("payout", "demand_speed", "price_cost", "price_pressure") else "1e9"
                domain = f"[{lower}, {maximum}] for active values"
            elif path_now == ("behavior", "anchors"):
                domain = "≥2 ordered points, x in signal domain, y in [0,1]"
            elif path_now[:2] == ("measurement", "classes") and name in ("percentiles", "thresholds", "labels"):
                domain = {"percentiles": "ordered cuts in (0,1)", "thresholds": "ordered nonnegative cuts",
                          "labels": "distinct nonblank labels, one more than cuts"}[name]
            elif path_now == ("measurement", "size_cuts"):
                domain = "two increasing positive worker counts"
            yield dict(path=".".join(path_now), section=section, category=category,
                       name=meaning, symbol=metadata["symbol"], unit=unit, rule=rule,
                       domain=domain, default=value, status="Implemented",
                       mode="Advanced" if len(path_now) > 2 or category == NUMERIC else "Basic")
    return tuple(visit(Scenario()))


def reference():
    columns = ("path", "symbol", "name", "unit", "domain", "default", "category", "rule", "status", "mode")
    lines = ["# Parameter reference", "", "Generated from the versioned model schema. CU denotes currency units.", ""]
    entries = parameters()
    for section in dict.fromkeys(e["section"] for e in entries):
        lines.extend([f"## {section}", "", "| Parameter | Symbol | Meaning | Unit | Domain | Default | Category | Rule | Status | Mode |",
                      "|---|---|---|---|---|---|---|---|---|---|"])
        for entry in (e for e in entries if e["section"] == section):
            cells = [json.dumps(entry[c], ensure_ascii=False) if c == "default" else entry[c] for c in columns]
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    lines.extend(["## Deferred controls", "", "| Section | Mechanism | Availability |", "|---|---|---|"])
    lines.extend(f"| {section} | {label} | {phase} |" for section, label, phase in DEFERRED)
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(reference(), end="")
