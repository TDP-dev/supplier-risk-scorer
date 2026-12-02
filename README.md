# Supplier risk scorer

A Python script that scores suppliers for risk, sorts them into four tiers, and explains
every score.

**Live scorecard: https://tdp-dev.github.io/supplier-risk-scorer/**

![The scorecard: suppliers in each tier and a chart of spend against risk score](docs/screenshot.png)

## Why I made it

My senior capstone was a supplier risk system for a real client, so the code isn't mine to
share. This is my own small version of the same idea, written from scratch with made-up
suppliers and my own rules, so there is something public to look at.

The point of it: when someone asks "why is this supplier rated High?", there should be a
straight answer. So the rules are in one readable file, and every score comes with the
reasons behind it and how many points each one added.

## What it does

1. Reads a CSV of suppliers ([data/suppliers.csv](data/suppliers.csv), 40 fake ones).
2. Scores each one from 0 to 100 (higher = riskier) in three areas:
   - **Delivery**: on-time delivery and lead time
   - **Quality**: defect rate, open corrective actions, time since the last audit
   - **Continuity**: financial health, single sourcing, location risk, ISO 9001
3. Combines the three into an overall score and a tier: Low, Moderate, High or Critical.
4. Writes a CSV of results and a scorecard web page.

```
$ python score.py

Scored 40 suppliers

Tier       Suppliers    Annual spend   Share
Critical           4      $5,094,000     15%
High               5      $3,036,000      9%
Moderate          12     $11,147,000     33%
Low               19     $14,889,000     44%

Riskiest suppliers:
  Harlow Machining         Critical  score  84.2   On-time delivery: 82.5% (target 98%)
  Ivy Electronics          Critical  score  80.3   On-time delivery: 86.0% (target 98%)
  Quarry Logistics         Critical  score  73.5   On-time delivery: 88.7% (target 98%)
  Dunmore Electronics      Critical  score  71.8   On-time delivery: 85.2% (target 98%)
  Kestrel Machining        High      score  45.8   On-time delivery: 87.1% (target 98%)
```

## How a score is worked out

Every measure has a "good" value and a "bad" value in [rules.toml](rules.toml). At the good
value or better a supplier gets 0 risk points, at the bad value or worse it gets 100, and in
between it's a straight line.

One supplier by hand, Orchard Tooling:

| Measure | Value | Good / bad | Risk points | Weight |
|---|---|---|---|---|
| On-time delivery | 84.0% | 98 / 85 | 100 | 65% of Delivery |
| Lead time | 36 days | 14 / 60 | 47.8 | 35% of Delivery |

Delivery = 100 x 0.65 + 47.8 x 0.35 = **81.7**. Quality works out to 15.9 and Continuity to
26.0 the same way. Overall = 81.7 x 0.35 + 15.9 x 0.35 + 26.0 x 0.30 = **42.0**.

42.0 on its own is Moderate. But there's one more rule: if any single area scores 80 or more,
the supplier is at least High. A supplier that delivers this late is a problem even if its
quality and finances look fine, and I didn't want the average hiding that. So Orchard Tooling
comes out **High**, and the scorecard says why.

Two other choices worth knowing about:

- **Missing data counts as full risk.** If we don't know when a supplier was last audited, we
  can't call that safe. The results flag what's missing so someone can go fill it in.
- **No AI in the scoring.** It's plain rules and arithmetic, so the same input always gives the
  same score and anyone can check it by hand.

## Run it

Needs Python 3.11 or newer. Nothing to install.

```bash
python score.py                              # score the sample suppliers
python -m unittest discover tests -v         # run the tests
python score.py --suppliers your_file.csv    # score your own list (same columns as the sample)
```

To change how scoring works, edit `rules.toml` and run it again. The script checks that the
weights still add up to 1 before it scores anything.

## What's in the repo

```
score.py                  run this. Reads the CSV, scores it, writes the results
scoring.py                the scoring logic
rules.toml                weights, good/bad values and tier cutoffs
report.py                 builds the scorecard page
report_template.html      the scorecard's layout, styles and chart code
data/suppliers.csv        40 fake suppliers
scripts/make_sample_data.py   creates the fake suppliers
tests/test_scoring.py     15 tests for the scoring logic
output/scored_suppliers.csv   results as a CSV
docs/index.html           results as a web page (the live link)
```

## Built with

Python (standard library only) for the scoring, and plain HTML, CSS and JavaScript for the
scorecard page. I built this with Claude as a coding partner.

More of my work: [tdp-dev.github.io](https://tdp-dev.github.io)
