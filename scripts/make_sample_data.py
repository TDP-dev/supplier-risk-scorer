"""Makes data/suppliers.csv with 40 fake suppliers.

None of these companies are real. I gave the generator a few "types" of supplier
(solid, late, quality problems, fragile, a mess) so the scorer has something to find.
The seed is fixed so the file comes out the same every time.

Run it from the repo root:  python scripts/make_sample_data.py
"""

import csv
import random
from pathlib import Path

random.seed(42)

OUT = Path(__file__).resolve().parent.parent / "data" / "suppliers.csv"

FIRST = ["Alder", "Brightwater", "Cobalt", "Dunmore", "Eastgate", "Fairmont", "Garnet", "Hollis",
         "Ironbridge", "Juniper", "Kestrel", "Lakeview", "Marlow", "Northfield", "Orchard", "Pinecrest",
         "Quarry", "Redwood", "Stonegate", "Tamarack", "Upland", "Vantage", "Westbrook", "Yarrow",
         "Ashby", "Birch", "Cedar", "Delmar", "Elm", "Foxhill", "Glenrock", "Harlow", "Ivy", "Kingsford",
         "Linden", "Maple", "Newhall", "Oakmont", "Preston", "Ridgeway"]

CATEGORIES = {
    "Machined parts": ["Machining", "Precision", "Metalworks"],
    "Electronics": ["Electronics", "Circuits", "Controls"],
    "Packaging": ["Packaging", "Containers"],
    "Raw materials": ["Metals", "Polymers", "Materials"],
    "Tooling": ["Tool and Die", "Tooling"],
    "Logistics": ["Freight", "Logistics"],
}

# type of supplier: (how common, then a low-high range for each number)
TYPES = {
    #            share  on-time     lead     defects ppm   CARs    audit mo  finance   single  location
    "solid":    (0.48, (96, 99.8), (7, 24),  (40, 500),    (0, 1), (2, 12),  (68, 95), 0.12,   (1, 2)),
    "late":     (0.15, (82, 91),   (28, 65), (150, 900),   (0, 2), (4, 16),  (55, 85), 0.20,   (1, 4)),
    "quality":  (0.14, (92, 98),   (10, 30), (2200, 6500), (2, 6), (10, 30), (55, 85), 0.20,   (1, 3)),
    "fragile":  (0.13, (93, 99),   (12, 35), (100, 700),   (0, 1), (6, 20),  (28, 50), 0.75,   (3, 5)),
    "mess":     (0.10, (80, 89),   (35, 70), (1800, 5500), (2, 5), (18, 34), (30, 55), 0.60,   (2, 5)),
}


def pick_type():
    r = random.random()
    for name, values in TYPES.items():
        r -= values[0]
        if r <= 0:
            return name
    return "solid"


def main():
    rows = []
    names = random.sample(FIRST, 40)
    for i, first in enumerate(names, start=1):
        category = random.choice(list(CATEGORIES))
        kind = pick_type()
        _, on_time, lead, defects, cars, audit, finance, single_chance, location = TYPES[kind]
        rows.append({
            "supplier_id": f"S{i:03d}",
            "supplier_name": f"{first} {random.choice(CATEGORIES[category])}",
            "category": category,
            "annual_spend": int(round(random.lognormvariate(13.2, 1.0), -3)),
            "on_time_delivery_pct": round(random.uniform(*on_time), 1),
            "lead_time_days": random.randint(*lead),
            "defect_rate_ppm": int(round(random.uniform(*defects), -1)),
            "open_corrective_actions": random.randint(*cars),
            "months_since_audit": random.randint(*audit),
            "financial_health_score": random.randint(*finance),
            "single_source": "yes" if random.random() < single_chance else "no",
            "location_risk": random.randint(*location),
            "iso_9001_certified": "no" if random.random() < (0.45 if kind in ("fragile", "mess") else 0.1) else "yes",
        })

    # Real supplier lists always have gaps, so blank out a couple of values on purpose.
    rows[6]["months_since_audit"] = ""
    rows[21]["financial_health_score"] = ""

    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} suppliers to {OUT}")


if __name__ == "__main__":
    main()
