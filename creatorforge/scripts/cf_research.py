#!/usr/bin/env python3
"""Collect real, citable research signals for a topic (stdlib only).

This script complements the model's own web search. It only reports what public
endpoints actually return and never invents volumes or view counts.

Subcommands
  suggest     Autocomplete suggestions (Google web / YouTube) with optional
              question-modifier and alphabet expansion. Suggestions show what
              people type; they are NOT search volume.
  pageviews   Wikipedia daily page views for an article (attention proxy) with
              a simple trend comparison (last N days vs previous N days).
  report      Merge one or more JSON outputs into a Markdown evidence table.

Examples
  cf_research.py suggest "kancil dan buaya" --hl id --gl ID --sources google,youtube --expand questions --out 01_research/suggest.json
  cf_research.py pageviews "Kancil" --project id.wikipedia --days 90 --out 01_research/wiki.json
  cf_research.py report 01_research/suggest.json 01_research/wiki.json --out 01_research/signals.md

Network failures are reported as limitations instead of crashing, so the
research report can state exactly what could not be accessed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import string
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import md_table, now_iso, ok, save_json, warn, write_text, load_json  # noqa: E402

UA = "CreatorForgeResearch/1.0 (content research script)"

QUESTION_MODIFIERS = {
    "id": ["apa itu", "kenapa", "mengapa", "bagaimana", "cara", "siapa", "kapan", "dimana", "berapa", "apakah",
           "fakta", "mitos", "sejarah", "asal usul", "vs", "untuk", "tanpa", "terbaik", "contoh", "arti"],
    "en": ["what is", "why", "how", "who", "when", "where", "how much", "is", "can", "facts", "myth", "history",
           "origin", "vs", "for", "without", "best", "example", "meaning"],
}


def http_get(url: str, timeout: int = 12) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json,text/plain,*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
        try:
            return resp.status, raw.decode(charset, errors="replace")
        except LookupError:
            return resp.status, raw.decode("utf-8", errors="replace")


def google_suggest(query: str, hl: str, gl: str, source: str) -> list[str]:
    params = {"client": "firefox", "hl": hl, "gl": gl, "q": query}
    if source == "youtube":
        params["ds"] = "yt"
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(params)
    _, body = http_get(url)
    data = json.loads(body)
    if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list):
        return [s if isinstance(s, str) else s[0] for s in data[1]]
    return []


def cmd_suggest(args) -> None:
    lang = args.hl.split("-")[0]
    seeds = [args.query]
    if "questions" in args.expand:
        mods = QUESTION_MODIFIERS.get(lang, QUESTION_MODIFIERS["en"])
        seeds += [f"{m} {args.query}" for m in mods] + [f"{args.query} {m}" for m in mods[-8:]]
    if "alphabet" in args.expand:
        seeds += [f"{args.query} {c}" for c in string.ascii_lowercase]
    seeds = seeds[: args.max_queries]

    results = {"tool": "cf_research.suggest", "retrieved_at": now_iso(), "query": args.query, "hl": args.hl,
               "gl": args.gl, "data_type": "observation: autocomplete suggestions (not search volume)",
               "sources": {}, "limitations": []}
    for src in args.sources.split(","):
        src = src.strip()
        bucket: dict[str, list[str]] = {}
        errors = 0
        for seed in seeds:
            try:
                bucket[seed] = google_suggest(seed, args.hl, args.gl, src)
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                errors += 1
                if errors == 1:
                    results["limitations"].append(f"{src}: request failed ({exc.__class__.__name__}: {exc}). Network/endpoint may be blocked.")
                if errors >= 3:
                    results["limitations"].append(f"{src}: stopped after 3 failures.")
                    break
            time.sleep(args.delay)
        flat: dict[str, int] = {}
        for seed, sugg in bucket.items():
            for rank, s in enumerate(sugg):
                # Count how many seeds surface a suggestion, weighted by rank (observation only)
                flat[s] = flat.get(s, 0) + max(1, 10 - rank)
        ranked = sorted(flat.items(), key=lambda kv: -kv[1])
        results["sources"][src] = {
            "endpoint": "suggestqueries.google.com" + (" (ds=yt)" if src == "youtube" else ""),
            "seeds_queried": len(bucket),
            "by_seed": bucket,
            "top_suggestions": [{"text": t, "prominence": p} for t, p in ranked[: args.top]],
        }
    if args.out:
        save_json(args.out, results)
        ok(f"Saved {args.out}")
    for src, data in results["sources"].items():
        print(f"\n## {src} — top suggestions (prominence = rank-weighted frequency across seeds, NOT volume)")
        for item in data["top_suggestions"][:25]:
            print(f"- {item['text']}  ({item['prominence']})")
    for lim in results["limitations"]:
        warn(lim)


def cmd_pageviews(args) -> None:
    end = dt.date.today() - dt.timedelta(days=1)
    start = end - dt.timedelta(days=args.days - 1)
    article = urllib.parse.quote(args.article.replace(" ", "_"), safe="")
    url = (f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{args.project}/all-access/user/"
           f"{article}/daily/{start:%Y%m%d}00/{end:%Y%m%d}00")
    out = {"tool": "cf_research.pageviews", "retrieved_at": now_iso(), "article": args.article, "project": args.project,
           "source_url": url, "data_type": "verified: Wikimedia pageviews API (attention proxy, not platform demand)",
           "daily": [], "summary": {}, "limitations": []}
    try:
        _, body = http_get(url)
        items = json.loads(body).get("items", [])
        out["daily"] = [{"date": it["timestamp"][:8], "views": it["views"]} for it in items]
    except urllib.error.HTTPError as exc:
        out["limitations"].append(f"HTTP {exc.code}: article may not exist on {args.project} (check exact title).")
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        out["limitations"].append(f"Request failed: {exc}")
    views = [d["views"] for d in out["daily"]]
    if views:
        half = max(1, min(30, len(views) // 2))
        recent = sum(views[-half:]) / half
        prev = sum(views[-2 * half:-half]) / half if len(views) >= 2 * half else None
        out["summary"] = {
            "days": len(views),
            "total": sum(views),
            "avg_daily": round(sum(views) / len(views), 1),
            "recent_avg": round(recent, 1),
            "previous_avg": round(prev, 1) if prev is not None else None,
            "change_pct": round((recent - prev) / prev * 100, 1) if prev else None,
            "peak": max(out["daily"], key=lambda d: d["views"]),
            "window_days": half,
        }
    if args.out:
        save_json(args.out, out)
        ok(f"Saved {args.out}")
    print(json.dumps(out["summary"] or {"limitations": out["limitations"]}, ensure_ascii=False, indent=2))


def cmd_report(args) -> None:
    lines = [f"# Research signals ({dt.date.today().isoformat()})", "",
             "Label data: **verified** = angka dari API publik yang dapat dicek ulang; **observation** = pola yang terlihat (mis. autocomplete), bukan volume.", ""]
    for f in args.files:
        data = load_json(f)
        tool = data.get("tool", "?")
        if tool == "cf_research.suggest":
            lines.append(f"## Autocomplete — \"{data['query']}\" (hl={data['hl']}, gl={data['gl']}) — {data['retrieved_at']}")
            lines.append(f"Tipe data: {data['data_type']}")
            for src, d in data.get("sources", {}).items():
                lines.append(f"\n### {src} ({d['endpoint']}, {d['seeds_queried']} seed)")
                lines.append(md_table(["#", "Saran", "Prominence"], [[i + 1, s["text"], s["prominence"]] for i, s in enumerate(d["top_suggestions"][:20])]))
        elif tool == "cf_research.pageviews":
            s = data.get("summary", {})
            lines.append(f"## Wikipedia pageviews — {data['article']} ({data['project']}) — {data['retrieved_at']}")
            lines.append(f"Tipe data: {data['data_type']}  ")
            lines.append(f"Sumber: {data['source_url']}")
            if s:
                lines.append(md_table(["Metrik", "Nilai"], [["Hari", s["days"]], ["Total views", s["total"]], ["Rata-rata harian", s["avg_daily"]],
                                                              [f"Rata-rata {s['window_days']} hari terakhir", s["recent_avg"]],
                                                              ["Rata-rata periode sebelumnya", s["previous_avg"]], ["Perubahan %", s["change_pct"]],
                                                              ["Puncak", f"{s['peak']['date']} ({s['peak']['views']})"]]))
        for lim in data.get("limitations", []):
            lines.append(f"- Keterbatasan: {lim}")
        lines.append("")
    text = "\n".join(lines)
    if args.out:
        write_text(args.out, text)
        ok(f"Saved {args.out}")
    else:
        print(text)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("suggest")
    p.add_argument("query")
    p.add_argument("--hl", default="id")
    p.add_argument("--gl", default="ID")
    p.add_argument("--sources", default="google,youtube")
    p.add_argument("--expand", default="questions", help="comma list: questions,alphabet,none")
    p.add_argument("--max-queries", type=int, default=30)
    p.add_argument("--delay", type=float, default=0.4)
    p.add_argument("--top", type=int, default=40)
    p.add_argument("--out")
    p.set_defaults(func=cmd_suggest)
    p = sub.add_parser("pageviews")
    p.add_argument("article")
    p.add_argument("--project", default="id.wikipedia")
    p.add_argument("--days", type=int, default=90)
    p.add_argument("--out")
    p.set_defaults(func=cmd_pageviews)
    p = sub.add_parser("report")
    p.add_argument("files", nargs="+")
    p.add_argument("--out")
    p.set_defaults(func=cmd_report)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
