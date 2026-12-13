#!/usr/bin/env python3
"""Flag mechanical, generic or hard-to-speak writing in a narration draft.

This is an editing aid for the Humanizer Engine (Stage 5). It does NOT detect
or evade AI detectors and makes no claim about them. It highlights patterns that
make narration sound like a template or like an article being read aloud:

- cliché / template phrases (config/humanizer_patterns.json)
- formal written-language markers and filler words
- "not only X but also Y" constructions
- monotone rhythm (low variation in sentence length)
- sentences too long to say in one breath
- repeated sentence openers and repeated 3-word phrases
- overuse of em dashes, exclamation marks or rhetorical questions

Usage
  cf_humanize_lint.py FILE [--lang id|en] [--json] [--out report.md] [--strict]

Exit code 0 always, unless --strict and the report has 'high' findings.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import clean_for_speech, config, normalize_token, read_text, sentences, words, write_text  # noqa: E402


def lint(raw: str, lang: str) -> dict:
    pats = config("humanizer_patterns")
    lp = pats.get(lang) or pats["en"]
    uni = pats["universal"]
    text = clean_for_speech(raw)
    sents = sentences(text)
    n_words = len(words(text)) or 1
    findings: list[dict] = []

    def add(sev: str, kind: str, msg: str, excerpt: str = "") -> None:
        findings.append({"severity": sev, "type": kind, "message": msg, "excerpt": excerpt[:140]})

    for c in lp["cliches"]:
        for m in re.finditer(c["pattern"], text, re.I):
            add("medium", "cliche", c["hint"], text[max(0, m.start() - 30): m.end() + 40].replace("\n", " "))

    for f in lp["fillers"]:
        cnt = len(re.findall(rf"\b{re.escape(f)}\b", text, re.I))
        if cnt >= 2:
            add("low", "filler", f"Kata pengisi '{f}' muncul {cnt}x — hapus yang tidak menambah makna.")
    formal = {f: len(re.findall(rf"\b{re.escape(f)}\b", text, re.I)) for f in lp["formal_markers"]}
    formal_total = sum(formal.values())
    if formal_total >= 3 or formal_total / n_words > 0.02:
        top = ", ".join(f"{k}×{v}" for k, v in formal.items() if v)
        add("medium", "formal", f"Penanda bahasa tulis formal ({top}). Narasi untuk didengar: pakai bahasa lisan.")

    nobut = re.findall(lp["not_only_but_also"], text, re.I | re.S)
    if len(nobut) >= 2:
        add("medium", "pattern", f"Pola 'bukan hanya… tetapi juga…' muncul {len(nobut)}x — terdengar seperti template.")

    lengths = [len(words(s)) for s in sents if words(s)]
    stats = {}
    if len(lengths) >= 4:
        mean = statistics.mean(lengths)
        sd = statistics.pstdev(lengths)
        cv = sd / mean if mean else 0
        stats = {"sentences": len(lengths), "mean_words": round(mean, 1), "stdev": round(sd, 1), "cv": round(cv, 2),
                 "min": min(lengths), "max": max(lengths)}
        if cv < uni["sentence_length_cv_min"]:
            add("medium", "rhythm", f"Ritme monoton: panjang kalimat terlalu seragam (CV {cv:.2f}). Campur kalimat sangat pendek dan sedang.")
    for s in sents:
        n = len(words(s))
        if n >= lp["sentence_very_long_words"]:
            add("high", "breath", f"Kalimat {n} kata — terlalu panjang untuk satu tarikan napas.", s)
        elif n >= lp["sentence_long_words"]:
            add("low", "breath", f"Kalimat {n} kata — pertimbangkan dipecah.", s)

    openers = Counter(normalize_token(words(s)[0]) + " " + normalize_token(words(s)[1]) if len(words(s)) > 1 else normalize_token(words(s)[0])
                      for s in sents if words(s))
    for op, cnt in openers.items():
        if cnt > uni["repeated_opener_max"] and len(op) > 2:
            add("medium", "repetition", f"{cnt} kalimat dibuka dengan '{op}'.")

    toks = [normalize_token(w) for w in words(text)]
    tri = Counter(" ".join(toks[i:i + 3]) for i in range(len(toks) - 2))
    stop = {"yang di dalam", "di dalam sebuah", "and the of"}
    for t, cnt in tri.most_common(10):
        if cnt >= uni["repeated_trigram_min_count"] and t not in stop:
            add("low", "repetition", f"Frasa '{t}' diulang {cnt}x.")

    dashes = len(re.findall(r"—|–| - ", text))
    if dashes / n_words * 100 > uni["em_dash_per_100_words_max"]:
        add("low", "punctuation", f"Tanda pisah (—) {dashes}x: terlalu sering untuk narasi lisan; ganti koma/titik.")
    if sents:
        excl = sum(1 for s in sents if s.rstrip().endswith("!")) / len(sents)
        ques = sum(1 for s in sents if s.rstrip().endswith("?")) / len(sents)
        if excl > uni["exclamation_ratio_max"]:
            add("medium", "tone", f"{excl:.0%} kalimat berakhir '!' — semua terdengar dramatis; sisakan untuk puncak.")
        if ques > uni["question_ratio_max"]:
            add("low", "tone", f"{ques:.0%} kalimat berupa pertanyaan — kurangi pertanyaan retoris.")

    triads = len(re.findall(r"\b\w+, \w+,? (dan|and|serta) \w+", text))
    if triads >= 3:
        add("low", "pattern", f"Pola daftar tiga ('A, B, dan C') muncul {triads}x — struktur terlalu simetris.")

    sev_rank = {"high": 3, "medium": 2, "low": 1}
    findings.sort(key=lambda f: -sev_rank[f["severity"]])
    counts = Counter(f["severity"] for f in findings)
    return {"language": lang, "words": n_words, "stats": stats, "counts": dict(counts), "findings": findings,
            "disclaimer": "Alat bantu penyuntingan agar narasi natural. Bukan detektor AI dan tidak menjamin lolos AI detector."}


def to_markdown(rep: dict) -> str:
    lines = ["# Humanizer review", "", rep["disclaimer"], "",
             f"Kata: {rep['words']} | Temuan: high {rep['counts'].get('high', 0)}, medium {rep['counts'].get('medium', 0)}, low {rep['counts'].get('low', 0)}"]
    if rep["stats"]:
        s = rep["stats"]
        lines.append(f"Ritme: {s['sentences']} kalimat, rata-rata {s['mean_words']} kata (min {s['min']}, max {s['max']}, CV {s['cv']})")
    lines.append("")
    for f in rep["findings"]:
        ex = f" — “{f['excerpt']}”" if f["excerpt"] else ""
        lines.append(f"- **{f['severity']}** [{f['type']}] {f['message']}{ex}")
    if not rep["findings"]:
        lines.append("- Tidak ada pola mekanis yang terdeteksi. Tetap baca keras-keras sebelum final.")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--lang", default="id")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    rep = lint(read_text(args.file), args.lang)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(to_markdown(rep))
    if args.out:
        write_text(args.out, to_markdown(rep))
    if args.strict and rep["counts"].get("high"):
        sys.exit(2)


if __name__ == "__main__":
    main()
