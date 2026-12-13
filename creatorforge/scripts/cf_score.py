#!/usr/bin/env python3
"""Rank content concepts with the CreatorForge editorial score (0-100).

Input: concepts.json (see schemas/concepts.schema.json). Each concept carries
sub-scores 0-10 for seven criteria. Weights come from config/defaults.json:
  trend 20%, hook 20%, audience 15%, retention 15%, originality 10%,
  visual 10%, production ease 10%.

The score is an editorial judgement, never a probability of going viral.

Usage
  cf_score.py concepts.json [--assign-codes] [--out ranked.json] [--md concepts.md]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import config, fail, load_json, load_schema, md_table, ok, save_json, validate_schema, warn, write_text  # noqa: E402

CODES = "ABCDEFGHIJ"


def score(concept: dict, weights: dict) -> float:
    s = concept["scores"]
    total = sum(float(s[k]) * w for k, w in weights.items()) * 10
    return round(total, 1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("concepts")
    ap.add_argument("--assign-codes", action="store_true", help="re-letter concepts A, B, C... by rank")
    ap.add_argument("--out", help="write ranked JSON (default: overwrite input)")
    ap.add_argument("--md", help="write Markdown summary table")
    args = ap.parse_args()

    data = load_json(args.concepts)
    errs = validate_schema(data, load_schema("concepts"))
    if errs:
        fail("concepts.json invalid:\n  - " + "\n  - ".join(errs[:20]))
    sc = config()["scoring"]
    weights = sc["weights"]
    if abs(sum(weights.values()) - 1.0) > 1e-6:
        fail(f"Scoring weights must sum to 1.0 (got {sum(weights.values())})")
    concepts = data["concepts"]
    n = len(concepts)
    if n < sc["min_concepts"]:
        warn(f"Only {n} concept(s); CreatorForge recommends {sc['min_concepts']}-{sc['max_concepts']} genuinely different concepts.")
    titles = [c["title"].strip().lower() for c in concepts]
    if len(set(titles)) != len(titles):
        warn("Duplicate concept titles found — concepts must be genuinely different, not title variations.")
    types = [c.get("content_type", "").strip().lower() for c in concepts if c.get("content_type")]
    if types and len(set(types)) < min(3, len(types)):
        warn("Most concepts share the same content_type — explore more formats (myth vs fact, POV, mini-series, what-if...).")

    for c in concepts:
        c["total"] = score(c, weights)
    concepts.sort(key=lambda c: (-c["total"], -c["scores"]["hook_strength"]))
    if args.assign_codes:
        for i, c in enumerate(concepts):
            c["code"] = CODES[i]
    data["concepts"] = concepts
    data["scoring_note"] = "Skor editorial 0-100 (bobot: tren 20, hook 20, audiens 15, retensi 15, orisinalitas 10, visual 10, kemudahan produksi 10). Bukan probabilitas viral."
    save_json(args.out or args.concepts, data)

    labels = sc["labels"]
    short = {"trend_relevance": "Tren", "hook_strength": "Hook", "audience_fit": "Audiens", "retention_potential": "Retensi",
             "originality": "Orisinal", "visual_potential": "Visual", "production_ease": "Produksi"}
    rows = []
    for c in concepts:
        rows.append([c.get("code", "-"), c["title"], c["total"]] + [c["scores"][k] for k in weights] + [c.get("difficulty", "-")])
    table = md_table(["Kode", "Konsep", "Skor"] + [short[k] for k in weights] + ["Kesulitan"], rows)
    print(table)
    print()
    print("Bobot: " + ", ".join(f"{labels[k]} {int(w * 100)}%" for k, w in weights.items()))
    if args.md:
        write_text(args.md, "# Peringkat konsep\n\n" + table + "\n\n" + data["scoring_note"] + "\n")
        ok(f"Saved {args.md}")
    ok(f"Ranked {n} concept(s) → {args.out or args.concepts}")


if __name__ == "__main__":
    main()
