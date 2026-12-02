"""Builds the scorecard web page (docs/index.html).

The page layout lives in report_template.html. This file just packs the results into JSON
and drops them into the template, so the page works as a single file with nothing to load.
"""

import json
from pathlib import Path

import scoring

TEMPLATE = Path(__file__).resolve().parent / "report_template.html"


def build_data(results, rules):
    suppliers = []
    for r in results:
        s = r["supplier"]
        suppliers.append({
            "id": s["supplier_id"],
            "name": s["supplier_name"],
            "category": s["category"],
            "spend": int(s["annual_spend"]),
            "tier": r["tier"],
            "score": r["overall_score"],
            "scores": r["category_scores"],
            "raised_by": r["raised_by"],
            "reasons": r["reasons"],
            "missing": r["missing"],
        })

    total_spend = sum(s["spend"] for s in suppliers)
    tiers = []
    for tier in reversed(scoring.TIER_ORDER):
        group = [s for s in suppliers if s["tier"] == tier]
        spend = sum(s["spend"] for s in group)
        tiers.append({"tier": tier, "count": len(group), "spend": spend,
                      "share": round(100 * spend / total_spend, 1)})

    # The rules go on the page too, so anyone reading it can see how the scores were made.
    categories = []
    for key, category in rules["categories"].items():
        factors = []
        for rule in category["factors"].values():
            unit = rule.get("unit", "")
            if "risky_answer" in rule:
                no_risk = "no" if rule["risky_answer"] == "yes" else "yes"
                factors.append({"label": rule["label"], "weight": rule["weight"],
                                "good": no_risk.capitalize(), "bad": rule["risky_answer"].capitalize()})
            else:
                factors.append({"label": rule["label"], "weight": rule["weight"],
                                "good": f"{rule['good']}{unit}", "bad": f"{rule['bad']}{unit}"})
        categories.append({"key": key, "label": category["label"], "weight": category["weight"], "factors": factors})

    return {
        "suppliers": suppliers,
        "tiers": tiers,
        "total_spend": total_spend,
        "cutoffs": rules["tiers"],
        "override": rules["override"]["category_score"],
        "categories": categories,
    }


def write_report(results, rules, path):
    data = json.dumps(build_data(results, rules), indent=1)
    data = data.replace("</", "<\\/")   # so a "</script>" inside the data can't end the script tag
    html = TEMPLATE.read_text().replace("/*REPORT_DATA*/null", data)
    path.parent.mkdir(exist_ok=True)
    path.write_text(html)
