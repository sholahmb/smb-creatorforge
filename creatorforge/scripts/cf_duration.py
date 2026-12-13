#!/usr/bin/env python3
"""Estimate spoken duration of a narration, or the word budget for a target duration.

The estimate uses clean spoken words (audio tags, SSML and speaker labels removed)
at a words-per-minute rate chosen by language and delivery style, plus pause
time from punctuation, line breaks and pause tags. Treat it as a planning
estimate: the real voice-over audio is the final clock.

Usage
  cf_duration.py estimate FILE_OR_TEXT [--lang id] [--style energetic] [--target 60] [--json]
  cf_duration.py budget --seconds 60 [--lang id] [--style conversational] [--pause-share 0.12]
  cf_duration.py styles [--lang id]

Styles (config/defaults.json speech.wpm): default, calm, reflective, documentary,
conversational, energetic, fast, children, authoritative, humorous.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import AUDIO_TAG_RE, clean_for_speech, config, fail, find_audio_tags, word_count  # noqa: E402


def wpm_for(lang: str, style: str) -> float:
    table = config()["speech"]["wpm"]
    lang_t = table.get(lang) or table["_fallback"]
    return float(lang_t.get(style) or lang_t.get("default") or table["_fallback"]["default"])


def pause_seconds(raw: str) -> float:
    p = config()["speech"]["pause_seconds"]
    total = 0.0
    tags = [t.lower() for t in find_audio_tags(raw)]
    total += sum(p["long_pause_tag"] for t in tags if "long pause" in t)
    total += sum(p["short_pause_tag"] for t in tags if "short pause" in t)
    total += sum(p["pause_tag"] for t in tags if t == "pause")
    for m in re.finditer(r"<break\s+time=\"?([0-9.]+)\s*(m?s)", raw, re.I):
        v = float(m.group(1))
        total += v / 1000 if m.group(2).lower() == "ms" else v
    text = clean_for_speech(raw)
    ell = len(re.findall(r"\.\.\.|…", text))
    text_no_ell = re.sub(r"\.\.\.|…", " ", text)
    total += ell * p["ellipsis"]
    total += len(re.findall(r"[.](?=\s|$)", text_no_ell)) * p["period"]
    total += len(re.findall(r",", text_no_ell)) * p["comma"]
    total += len(re.findall(r"\?", text_no_ell)) * p["question"]
    total += len(re.findall(r"!", text_no_ell)) * p["exclamation"]
    total += len(re.findall(r"\s[—–-]\s|—", text_no_ell)) * p["dash"]
    paragraphs = len([b for b in re.split(r"\n\s*\n", text) if b.strip()])
    total += max(0, paragraphs - 1) * p["paragraph"]
    lines = len([ln for ln in text.splitlines() if ln.strip()])
    total += max(0, lines - paragraphs) * p["line_break"]
    return round(total, 2)


def estimate(raw: str, lang: str, style: str) -> dict:
    clean = clean_for_speech(raw)
    n_words = word_count(clean)
    wpm = wpm_for(lang, style)
    speech = n_words / wpm * 60
    pauses = pause_seconds(raw)
    rng = config()["speech"]["range_pct"]
    total = speech + pauses
    digits = re.findall(r"\b\d[\d.,:/%-]*\b", clean)
    return {
        "words": n_words,
        "characters_clean": len(clean),
        "characters_raw": len(raw),
        "audio_tags": len(AUDIO_TAG_RE.findall(raw)),
        "wpm": wpm,
        "speech_seconds": round(speech, 1),
        "pause_seconds": pauses,
        "estimate_seconds": round(total, 1),
        "range_seconds": [round(total * (1 - rng), 1), round(total * (1 + rng), 1)],
        "numbers_to_check": digits[:20],
    }


def cmd_estimate(args) -> None:
    src = args.source
    raw = Path(src).read_text(encoding="utf-8") if Path(src).exists() else src
    res = estimate(raw, args.lang, args.style)
    if args.target:
        diff = res["estimate_seconds"] - args.target
        res["target_seconds"] = args.target
        res["difference_seconds"] = round(diff, 1)
        wpm = res["wpm"]
        res["words_to_adjust"] = int(round(-diff / 60 * wpm))
        res["fits_target"] = abs(diff) <= max(2.0, args.target * 0.08)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    print(f"Kata (teks bersih): {res['words']} | WPM {res['wpm']:.0f} ({args.lang}/{args.style})")
    print(f"Bicara: {res['speech_seconds']} dtk + jeda: {res['pause_seconds']} dtk = ±{res['estimate_seconds']} dtk "
          f"(rentang {res['range_seconds'][0]}–{res['range_seconds'][1]} dtk)")
    print(f"Karakter: {res['characters_clean']} bersih / {res['characters_raw']} mentah (termasuk tag) | audio tags: {res['audio_tags']}")
    if res["numbers_to_check"]:
        print(f"Angka/simbol yang sebaiknya ditulis seperti diucapkan: {', '.join(res['numbers_to_check'])}")
    if args.target:
        status = "PAS" if res["fits_target"] else ("TERLALU PANJANG" if res["difference_seconds"] > 0 else "TERLALU PENDEK")
        print(f"Target {args.target} dtk → selisih {res['difference_seconds']:+} dtk [{status}]; "
              f"sesuaikan sekitar {res['words_to_adjust']:+d} kata")


def cmd_budget(args) -> None:
    wpm = wpm_for(args.lang, args.style)
    speak = args.seconds * (1 - args.pause_share)
    target = int(round(speak / 60 * wpm))
    rng = config()["speech"]["range_pct"]
    lo, hi = int(target * (1 - rng)), int(target * (1 + rng))
    out = {"seconds": args.seconds, "wpm": wpm, "pause_share": args.pause_share, "target_words": target, "range_words": [lo, hi]}
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        print(f"Durasi {args.seconds} dtk ({args.lang}/{args.style}, {wpm:.0f} wpm, {int(args.pause_share * 100)}% jeda) "
              f"→ target ±{target} kata (rentang {lo}–{hi}).")


def cmd_styles(args) -> None:
    table = config()["speech"]["wpm"].get(args.lang)
    if not table:
        fail(f"No WPM table for {args.lang}")
    for k, v in table.items():
        print(f"{k:15s} {v} wpm")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("estimate")
    p.add_argument("source", help="file path or literal text")
    p.add_argument("--lang", default="id")
    p.add_argument("--style", default="default")
    p.add_argument("--target", type=float)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_estimate)
    p = sub.add_parser("budget")
    p.add_argument("--seconds", type=float, required=True)
    p.add_argument("--lang", default="id")
    p.add_argument("--style", default="default")
    p.add_argument("--pause-share", type=float, default=0.12)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_budget)
    p = sub.add_parser("styles")
    p.add_argument("--lang", default="id")
    p.set_defaults(func=cmd_styles)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
