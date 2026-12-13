#!/usr/bin/env python3
"""Social media SEO & publishing kit validator/renderer (Stage 16).

Input: seo.json (schemas/seo.schema.json) written by the model from real keyword
research. The script checks platform limits from config/platforms.json and
basic SEO hygiene, then renders a copy-paste publishing kit in Markdown.

Checks
  - title/caption/description length per platform (hard limit + recommended)
  - primary keyword present early in title and in the first 150 chars of description
  - hashtag format (#NoSpaces), duplicates, count vs recommendation/limit
  - YouTube tags total length (≤500 chars) and forbidden < > characters
  - YouTube chapters (first at 0:00, ≥3, ≥10s apart)
  - AI-disclosure reminder

Usage
  cf_seo.py 11_publishing/seo.json [--out 11_publishing/publishing_kit.md] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import config, load_json, load_schema, normalize_token, ok, validate_schema, write_text  # noqa: E402


def norm(s: str) -> str:
    return " ".join(normalize_token(w) for w in s.split())


def check_hashtags(tags: list[str], spec: dict, where: str, issues: list) -> None:
    seen = set()
    for t in tags:
        if not re.fullmatch(r"#[\wÀ-ɏ]+", t):
            issues.append(("error", where, f"Hashtag tidak valid: '{t}' (harus diawali # tanpa spasi/tanda baca)"))
        k = t.lower()
        if k in seen:
            issues.append(("warn", where, f"Hashtag duplikat: {t}"))
        seen.add(k)
    rec = spec.get("hashtags_recommended")
    if rec and not (rec[0] <= len(tags) <= rec[1]):
        issues.append(("warn", where, f"{len(tags)} hashtag; rekomendasi {rec[0]}-{rec[1]}"))
    mx = spec.get("hashtags_max")
    if mx and len(tags) > mx:
        issues.append(("error", where, f"{len(tags)} hashtag melebihi batas {mx}"))


def chapters_ok(ch: list[dict], issues: list, where: str) -> None:
    def secs(ts: str) -> int:
        parts = [int(p) for p in ts.split(":")]
        return sum(p * 60 ** i for i, p in enumerate(reversed(parts)))
    if not ch:
        return
    times = [secs(c.get("time", "0:00")) for c in ch]
    if times[0] != 0:
        issues.append(("error", where, "Chapter pertama harus 0:00"))
    if len(ch) < 3:
        issues.append(("error", where, "Minimal 3 chapter"))
    for a, b in zip(times, times[1:]):
        if b - a < 10:
            issues.append(("error", where, "Setiap chapter minimal 10 detik"))
            break


def analyse(seo: dict) -> list[tuple[str, str, str]]:
    plats = config("platforms")["platforms"]
    issues: list[tuple[str, str, str]] = []
    for e in validate_schema(seo, load_schema("seo")):
        issues.append(("error", "schema", e))
    kw = norm(seo.get("primary_keyword", ""))
    for pname, data in seo.get("platforms", {}).items():
        spec = plats.get(pname)
        if not spec:
            issues.append(("warn", pname, "Platform tidak dikenal di config/platforms.json"))
            continue
        if spec.get("confidence") in ("medium", "low"):
            issues.append(("info", pname, f"Batas platform ber-confidence '{spec['confidence']}' — verifikasi di help center resmi sebelum publish."))
        if pname.startswith("youtube"):
            for t in data.get("titles", []):
                if len(t) > spec["title_max_chars"]:
                    issues.append(("error", pname, f"Judul {len(t)} karakter > {spec['title_max_chars']}: {t}"))
                elif len(t) > spec["title_recommended_chars"]:
                    issues.append(("warn", pname, f"Judul {len(t)} karakter (>{spec['title_recommended_chars']} bisa terpotong): {t}"))
                if re.search(r"[<>]", t):
                    issues.append(("error", pname, f"Judul YouTube tidak boleh berisi < atau >: {t}"))
                if kw and kw not in norm(t)[: max(60, len(kw) + 30)]:
                    issues.append(("info", pname, f"Keyword utama tidak muncul di awal judul: {t}"))
            desc = data.get("description", "")
            if len(desc) > spec["description_max_chars"]:
                issues.append(("error", pname, f"Deskripsi {len(desc)} > {spec['description_max_chars']}"))
            if kw and kw not in norm(desc[:150]):
                issues.append(("warn", pname, "Keyword utama belum ada di 150 karakter pertama deskripsi"))
            tags_len = sum(len(t) for t in data.get("tags", [])) + max(0, len(data.get("tags", [])) - 1)
            if tags_len > spec.get("tags_total_max_chars", 500):
                issues.append(("error", pname, f"Total panjang tag {tags_len} > {spec['tags_total_max_chars']}"))
            check_hashtags(data.get("hashtags", []), spec, pname, issues)
            chapters_ok(data.get("chapters", []), issues, pname)
        else:
            cap = data.get("caption", "")
            lim = spec.get("caption_max_chars")
            if lim and len(cap) > lim:
                issues.append(("error", pname, f"Caption {len(cap)} > {lim}"))
            if spec.get("caption_max_chars_api") and len(cap) > spec["caption_max_chars_api"]:
                issues.append(("warn", pname, f"Caption {len(cap)} > {spec['caption_max_chars_api']} (batas bila diposting via API/scheduler)"))
            first = cap.split("\n")[0]
            if len(first) > 125:
                issues.append(("info", pname, "Baris pertama caption >125 karakter; hook bisa terpotong 'more'."))
            if kw and kw not in norm(cap[:200]):
                issues.append(("warn", pname, "Keyword utama belum ada di awal caption"))
            inline = re.findall(r"#[\wÀ-ɏ]+", cap)
            check_hashtags(data.get("hashtags", []) or inline, spec, pname, issues)
    if not seo.get("ai_disclosure"):
        issues.append(("warn", "all", "Isi ai_disclosure: catat apakah label konten AI/sintetis perlu diaktifkan per platform."))
    return issues


def render_kit(seo: dict) -> str:
    plats = config("platforms")["platforms"]
    L = [f"# Publishing kit — {seo.get('primary_keyword', '')}", ""]
    L.append(f"**Keyword utama:** {seo.get('primary_keyword', '')}  ")
    if seo.get("secondary_keywords"):
        L.append(f"**Keyword pendukung:** {', '.join(seo['secondary_keywords'])}  ")
    L.append("")
    for pname, d in seo.get("platforms", {}).items():
        L += [f"## {plats.get(pname, {}).get('label', pname)}", ""]
        if d.get("titles"):
            L.append("**Opsi judul:**")
            for i, t in enumerate(d["titles"], 1):
                L.append(f"{i}. {t}  _({len(t)} karakter)_")
            L.append("")
        if d.get("description"):
            L += ["**Deskripsi:**", "```text", d["description"], "```", ""]
        if d.get("caption"):
            L += ["**Caption:**", "```text", d["caption"], "```", ""]
        if d.get("hashtags"):
            L += [f"**Hashtag:** `{' '.join(d['hashtags'])}`", ""]
        if d.get("tags"):
            L += [f"**Tags:** `{', '.join(d['tags'])}`", ""]
        if d.get("chapters"):
            L += ["**Chapters:**", "```text"] + [f"{c['time']} {c['title']}" for c in d["chapters"]] + ["```", ""]
        if d.get("cover_text"):
            L += [f"**Teks cover:** {d['cover_text']}", ""]
        if plats.get(pname, {}).get("ai_disclosure"):
            L += [f"> AI disclosure: {plats[pname]['ai_disclosure']}", ""]
    if seo.get("pinned_comment"):
        L += ["## Komentar tersemat", "```text", seo["pinned_comment"], "```", ""]
    if seo.get("posting_notes"):
        L += ["## Catatan posting"] + [f"- {n}" for n in seo["posting_notes"]] + [""]
    if seo.get("ai_disclosure"):
        L += ["## Pengungkapan AI", seo["ai_disclosure"], ""]
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("seo")
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    seo = load_json(args.seo)
    issues = analyse(seo)
    if args.json:
        print(json.dumps([{"level": a, "where": b, "message": c} for a, b, c in issues], ensure_ascii=False, indent=2))
    else:
        for lvl, where, msg in issues:
            print(f"[{lvl}] {where}: {msg}")
        print(f"{sum(1 for i in issues if i[0] == 'error')} error, {sum(1 for i in issues if i[0] == 'warn')} warning")
    if args.out:
        write_text(args.out, render_kit(seo))
        ok(f"Publishing kit → {args.out}")
    if any(i[0] == "error" for i in issues):
        sys.exit(2)


if __name__ == "__main__":
    main()
