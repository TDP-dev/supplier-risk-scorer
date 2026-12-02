"""Score a list of suppliers and write the results.

    python score.py
    python score.py --suppliers my_suppliers.csv --rules my_rules.toml

Writes:
    output/scored_suppliers.csv   every supplier with its scores, tier and reasons
    docs/index.html               the scorecard page (this is what the live link shows)
"""

import argparse
import csv
from pathlib import Path

import report
import scoring

ROOT = Path(__file__).resolve().parent


def read_suppliers(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def write_csv(results, rules, path):
    category_names = list(rules["categories"])
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["supplier_id", "supplier_name", "category", "annual_spend", "tier", "overall_score"]
            + [f"{name}_score" for name in category_names]
            + ["raised_by", "top_reasons", "missing_data"]
        )
        for r in results:
            s = r["supplier"]
            writer.writerow(
                [s["supplier_id"], s["supplier_name"], s["category"], s["annual_spend"], r["tier"], r["overall_score"]]
                + [r["category_scores"][name] for name in category_names]
                + [r["raised_by"] or "", " | ".join(reason["text"] for reason in r["reasons"]), ", ".join(r["missing"])]
            )


def print_summary(results):
    total_spend = sum(int(r["supplier"]["annual_spend"]) for r in results)
    print(f"\nScored {len(results)} suppliers\n")
    print(f"{'Tier':<10}{'Suppliers':>10}{'Annual spend':>16}{'Share':>8}")
    for tier in reversed(scoring.TIER_ORDER):
        group = [r for r in results if r["tier"] == tier]
        spend = sum(int(r["supplier"]["annual_spend"]) for r in group)
        print(f"{tier:<10}{len(group):>10}{'$' + format(spend, ','):>16}{spend / total_spend:>8.0%}")

    print("\nRiskiest suppliers:")
    for r in results[:5]:
        s = r["supplier"]
        print(f"  {s['supplier_name']:<24} {r['tier']:<9} score {r['overall_score']:>5}   {r['reasons'][0]['text']}")
    print()


def main():
    parser = argparse.ArgumentParser(description="Score suppliers for risk.")
    parser.add_argument("--suppliers", default=ROOT / "data" / "suppliers.csv", help="CSV of suppliers to score")
    parser.add_argument("--rules", default=ROOT / "rules.toml", help="scoring rules file")
    args = parser.parse_args()

    rules = scoring.load_rules(args.rules)
    results = scoring.score_all(read_suppliers(args.suppliers), rules)

    write_csv(results, rules, ROOT / "output" / "scored_suppliers.csv")
    report.write_report(results, rules, ROOT / "docs" / "index.html")
    print_summary(results)
    print("Wrote output/scored_suppliers.csv and docs/index.html")


if __name__ == "__main__":
    main()
