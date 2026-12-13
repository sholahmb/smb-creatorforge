#!/usr/bin/env python3
"""Subtitle & caption generator (Stage 14): SRT, VTT and styled ASS.

Sources (best first)
  --words words.json         word timings from cf_sync.py words (accurate)
  --storyboard storyboard.json  scene timings; words spread by length (approximate)

Presets (config/defaults.json subtitles): social (2-5 words, portrait),
karaoke (1-3 words, big, one line), standard (TV-style, 2 lines × 42 chars).

ASS output is burn-in ready (safe-zone margins for 9:16 platforms) and with
--highlight colours the active word (word-by-word "karaoke pop" style).

Usage
  cf_subtitles.py --words 04_audio/words.json --preset social --outdir 09_subtitles [--ass --highlight] [--width 1080 --height 1920]
  cf_subtitles.py --storyboard 07_storyboard/storyboard.json --preset standard --outdir 09_subtitles
  cf_subtitles.py check 09_subtitles/captions.srt [--preset social]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import (clean_for_speech, config, fail, fmt_ts, hex_to_rgb, load_json, ok, read_text,  # noqa: E402
                       warn, words, write_text)

PUNCT_BREAK = re.compile(r"[.!?…]$")
SOFT_BREAK = re.compile(r"[,;:—–]$")


def words_from_storyboard(sb: dict) -> list[dict]:
    out = []
    for sc in sb["scenes"]:
        st, en = sc.get("start"), sc.get("end")
        if not isinstance(st, (int, float)) or not isinstance(en, (int, float)):
            fail("Storyboard scenes need start/end (run cf_storyboard.py estimate or cf_sync.py retime).")
        text = clean_for_speech(sc.get("narration", ""))
        toks = text.split()
        if not toks:
            continue
        lens = [len(t) + 1 for t in toks]
        total = sum(lens)
        span = (en - st) * 0.94
        t = st + (en - st) * 0.03
        for tok, L in zip(toks, lens):
            d = span * L / total
            out.append({"text": tok, "start": round(t, 3), "end": round(t + d * 0.92, 3)})
            t += d
    return out


def group_cues(ws: list[dict], rules: dict) -> list[dict]:
    cues: list[dict] = []
    cur: list[dict] = []

    def text_of(items):
        return " ".join(w["text"] for w in items)

    def flush():
        nonlocal cur
        if cur:
            cues.append({"start": cur[0]["start"], "end": cur[-1]["end"], "words": cur})
        cur = []

    max_chars = rules["max_chars_per_line"] * rules["max_lines"]
    for i, w in enumerate(ws):
        if cur:
            gap = w["start"] - cur[-1]["end"]
            cand = text_of(cur + [w])
            too_long = len(cand) > max_chars or len(cur) + 1 > rules["max_words"]
            too_slow = w["end"] - cur[0]["start"] > rules["max_duration"]
            if gap > rules["gap_break"] or too_long or too_slow:
                flush()
        cur.append(w)
        if PUNCT_BREAK.search(w["text"]):
            flush()
        elif SOFT_BREAK.search(w["text"]) and len(text_of(cur)) >= max_chars * 0.5:
            flush()
    flush()
    # timing polish: min duration, no overlaps, small linger
    for i, c in enumerate(cues):
        nxt = cues[i + 1]["start"] if i + 1 < len(cues) else None
        end = max(c["end"] + 0.12, c["start"] + rules["min_duration"])
        if nxt is not None:
            end = min(end, nxt - 0.02)
        c["end"] = round(max(end, c["start"] + 0.2), 3)
    return cues


def wrap(text: str, max_chars: int, max_lines: int) -> list[str]:
    toks = text.split()
    if len(text) <= max_chars or max_lines == 1:
        return [text]
    # balanced two-line split
    best, best_score = None, 1e9
    for k in range(1, len(toks)):
        a, b = " ".join(toks[:k]), " ".join(toks[k:])
        score = abs(len(a) - len(b)) + (100 if len(a) > max_chars or len(b) > max_chars else 0)
        if score < best_score:
            best, best_score = [a, b], score
    return best or [text]


def strip_trailing(text: str) -> str:
    return re.sub(r"[,;:]$", "", text)


def to_srt(cues: list[dict], rules: dict, upper: bool) -> str:
    out = []
    for i, c in enumerate(cues, 1):
        txt = strip_trailing(" ".join(w["text"] for w in c["words"]))
        txt = txt.upper() if upper else txt
        out.append(f"{i}\n{fmt_ts(c['start'])} --> {fmt_ts(c['end'])}\n" + "\n".join(wrap(txt, rules["max_chars_per_line"], rules["max_lines"])) + "\n")
    return "\n".join(out)


def to_vtt(cues: list[dict], rules: dict, upper: bool) -> str:
    out = ["WEBVTT", ""]
    for c in cues:
        txt = strip_trailing(" ".join(w["text"] for w in c["words"]))
        txt = txt.upper() if upper else txt
        out.append(f"{fmt_ts(c['start'], '.')} --> {fmt_ts(c['end'], '.')}\n" + "\n".join(wrap(txt, rules["max_chars_per_line"], rules["max_lines"])) + "\n")
    return "\n".join(out)


def ass_color(hex_color: str, alpha: int = 0) -> str:
    r, g, b = hex_to_rgb(hex_color)
    return f"&H{alpha:02X}{b:02X}{g:02X}{r:02X}"


def ass_ts(t: float) -> str:
    cs = int(round(max(0, t) * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def ass_escape(t: str) -> str:
    return t.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


def to_ass(cues: list[dict], rules: dict, width: int, height: int, highlight: bool, upper: bool, font: str | None) -> str:
    st = config()["subtitles"]["ass"]
    portrait = height > width
    fs = int(height * (st["font_size_ratio_portrait"] if portrait else st["font_size_ratio_landscape"]))
    mv = int(height * (st["margin_v_ratio_portrait"] if portrait else st["margin_v_ratio_landscape"]))
    fontname = font or st["font"]
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{fontname},{fs},{ass_color(st['primary_color'])},{ass_color(st['highlight_color'])},{ass_color(st['outline_color'])},&H80000000,{-1 if st['bold'] else 0},0,0,0,100,100,0,0,1,{st['outline']},{st['shadow']},2,{int(width * 0.08)},{int(width * 0.08)},{mv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    hl = ass_color(st["highlight_color"])
    lines = []
    for c in cues:
        toks = [strip_trailing(w["text"]) if i == len(c["words"]) - 1 else w["text"] for i, w in enumerate(c["words"])]
        toks = [t.upper() if upper else t for t in toks]
        wrapped = wrap(" ".join(toks), rules["max_chars_per_line"], rules["max_lines"])
        # index where the line break happens
        first_len = len(wrapped[0].split()) if len(wrapped) > 1 else len(toks)
        def render(active: int | None) -> str:
            parts = []
            for i, t in enumerate(toks):
                piece = ass_escape(t)
                if active is not None and i == active:
                    piece = f"{{\\c{hl}}}{piece}{{\\r}}"
                parts.append(piece)
                if i == first_len - 1 and len(wrapped) > 1:
                    parts.append("\\N")
            return " ".join(parts).replace(" \\N ", "\\N")
        if highlight and len(c["words"]) > 1:
            for i, w in enumerate(c["words"]):
                s = w["start"] if i > 0 else c["start"]
                e = c["words"][i + 1]["start"] if i + 1 < len(c["words"]) else c["end"]
                if e - s < 0.02:
                    continue
                lines.append(f"Dialogue: 0,{ass_ts(s)},{ass_ts(e)},Caption,,0,0,0,,{render(i)}")
        else:
            lines.append(f"Dialogue: 0,{ass_ts(c['start'])},{ass_ts(c['end'])},Caption,,0,0,0,,{render(None)}")
    return head + "\n".join(lines) + "\n"


def check_srt(path: str, rules: dict) -> list[str]:
    txt = read_text(path)
    blocks = [b for b in re.split(r"\n\s*\n", txt.strip()) if b.strip()]
    issues = []
    prev_end = -1.0
    for b in blocks:
        ls = b.strip().splitlines()
        if len(ls) < 3:
            issues.append(f"Malformed block: {ls[:1]}")
            continue
        m = re.match(r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)", ls[1])
        if not m:
            issues.append(f"Bad timestamp line: {ls[1]}")
            continue
        g = list(map(int, m.groups()))
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        text = " ".join(ls[2:])
        if e <= s:
            issues.append(f"#{ls[0]} ends before it starts")
        if s < prev_end - 1e-3:
            issues.append(f"#{ls[0]} overlaps previous cue")
        if len(ls) - 2 > rules["max_lines"]:
            issues.append(f"#{ls[0]} has {len(ls) - 2} lines (max {rules['max_lines']})")
        for line in ls[2:]:
            if len(line) > rules["max_chars_per_line"] + 4:
                issues.append(f"#{ls[0]} line too long ({len(line)} chars)")
        cps = len(text) / max(0.01, e - s)
        if cps > rules["max_cps"] + 2:
            issues.append(f"#{ls[0]} reading speed {cps:.0f} cps > {rules['max_cps']}")
        if re.search(r"\[[^\]]+\]", text):
            issues.append(f"#{ls[0]} contains an audio tag")
        prev_end = e
    return issues


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd"); ap.add_argument("srt"); ap.add_argument("--preset", default="social")
        a = ap.parse_args()
        issues = check_srt(a.srt, config()["subtitles"][a.preset])
        for i in issues:
            print(f"[warn] {i}")
        print(f"{len(issues)} issue(s)")
        sys.exit(2 if issues else 0)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--words"); ap.add_argument("--storyboard")
    ap.add_argument("--preset", default="social", choices=["social", "standard", "karaoke"])
    ap.add_argument("--outdir", required=True); ap.add_argument("--basename", default="captions")
    ap.add_argument("--ass", action="store_true"); ap.add_argument("--highlight", action="store_true")
    ap.add_argument("--upper", action="store_true"); ap.add_argument("--font")
    ap.add_argument("--width", type=int); ap.add_argument("--height", type=int)
    args = ap.parse_args()
    rules = config()["subtitles"][args.preset]
    sb = load_json(args.storyboard) if args.storyboard else None
    if args.words:
        ws = load_json(args.words)["words"]
        source = "words"
    elif sb:
        ws = words_from_storyboard(sb)
        source = "storyboard-estimate"
        warn("Using scene-level timing: captions are approximate. Prefer --words after syncing to the real voice-over.")
    else:
        fail("Provide --words or --storyboard")
    ws = [w for w in ws if words(w["text"])]
    cues = group_cues(ws, rules)
    out = Path(args.outdir)
    write_text(out / f"{args.basename}.srt", to_srt(cues, rules, args.upper))
    write_text(out / f"{args.basename}.vtt", to_vtt(cues, rules, args.upper))
    made = ["srt", "vtt"]
    if args.ass:
        w = args.width or (sb or {}).get("format", {}).get("width") or 1080
        h = args.height or (sb or {}).get("format", {}).get("height") or 1920
        write_text(out / f"{args.basename}.ass", to_ass(cues, rules, w, h, args.highlight, args.upper, args.font))
        made.append("ass")
    issues = check_srt(str(out / f"{args.basename}.srt"), rules)
    ok(f"{len(cues)} cues ({source}, preset {args.preset}) → {out}/{args.basename}.({'|'.join(made)})")
    for i in issues[:15]:
        warn(i)


if __name__ == "__main__":
    main()
