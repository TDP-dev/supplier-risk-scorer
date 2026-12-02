"""The scoring logic. No file reading or printing in here (except loading the rules),
so it's easy to test.

Scores run 0 to 100 and higher means riskier.
"""

import tomllib

TIER_ORDER = ["Low", "Moderate", "High", "Critical"]


def load_rules(path):
    """Read rules.toml and make sure the weights add up before anything gets scored."""
    with open(path, "rb") as f:
        rules = tomllib.load(f)

    category_total = sum(c["weight"] for c in rules["categories"].values())
    if abs(category_total - 1) > 0.001:
        raise ValueError(f"Category weights add up to {category_total:.2f}, they need to add up to 1")

    for name, category in rules["categories"].items():
        factor_total = sum(f["weight"] for f in category["factors"].values())
        if abs(factor_total - 1) > 0.001:
            raise ValueError(f"Factor weights in '{name}' add up to {factor_total:.2f}, they need to add up to 1")
    return rules


def number_risk(value, good, bad):
    """Turn a number into 0-100 risk points.

    Works in both directions: for on-time delivery, good (98) is higher than bad (85).
    For defect rate it's the other way around. The same formula handles both.
    """
    points = (value - good) / (bad - good) * 100
    return max(0.0, min(100.0, points))


def factor_risk(raw_value, rule):
    """Risk points for one factor. Returns None if the value is missing."""
    text = str(raw_value).strip() if raw_value is not None else ""
    if text == "":
        return None
    if "risky_answer" in rule:  # yes/no factor
        return 100.0 if text.lower() == rule["risky_answer"] else 0.0
    return number_risk(float(text), rule["good"], rule["bad"])


def tier_for(score, tiers):
    if score >= tiers["critical"]:
        return "Critical"
    if score >= tiers["high"]:
        return "High"
    if score >= tiers["moderate"]:
        return "Moderate"
    return "Low"


def describe(factor_rule, raw_value):
    """One line for the "why" list, like "On-time delivery: 86.5% (target 98%)"."""
    if "risky_answer" in factor_rule:
        return factor_rule["risky_text"]
    unit = factor_rule.get("unit", "")
    return f"{factor_rule['label']}: {raw_value}{unit} (target {factor_rule['good']}{unit})"


def score_supplier(supplier, rules):
    """Score one supplier (a dict from the CSV). Returns the scores, the tier and the reasons."""
    category_scores = {}
    contributions = []   # (points added to the overall score, sentence)
    missing = []

    for category_name, category in rules["categories"].items():
        category_score = 0.0
        for column, rule in category["factors"].items():
            raw_value = supplier.get(column, "")
            risk = factor_risk(raw_value, rule)
            if risk is None:
                # No data is treated as the worst case. If we don't know, we can't call it safe.
                risk = 100.0
                missing.append(rule["label"])
                sentence = f"{rule['label']}: no data, scored as worst case"
            else:
                sentence = describe(rule, str(raw_value).strip())
            category_score += risk * rule["weight"]
            added = risk * rule["weight"] * category["weight"]
            if added > 0:
                contributions.append((added, sentence))
        category_scores[category_name] = round(category_score, 1)

    overall = sum(category_scores[name] * rules["categories"][name]["weight"] for name in category_scores)
    overall = round(overall, 1)
    tier = tier_for(overall, rules["tiers"])

    # Override: one very weak area bumps the supplier up to at least High.
    raised_by = None
    worst = max(category_scores, key=category_scores.get)
    if category_scores[worst] >= rules["override"]["category_score"] and TIER_ORDER.index(tier) < TIER_ORDER.index("High"):
        tier = "High"
        raised_by = rules["categories"][worst]["label"]

    contributions.sort(reverse=True)
    reasons = [
        {"points": round(points, 1), "text": sentence}
        for points, sentence in contributions[:3]
    ]

    return {
        "category_scores": category_scores,
        "overall_score": overall,
        "tier": tier,
        "raised_by": raised_by,
        "reasons": reasons,
        "missing": missing,
    }


def score_all(suppliers, rules):
    """Score every supplier and sort them riskiest first."""
    results = []
    for supplier in suppliers:
        result = score_supplier(supplier, rules)
        result["supplier"] = supplier
        results.append(result)
    results.sort(key=lambda r: (-TIER_ORDER.index(r["tier"]), -r["overall_score"]))
    return results
