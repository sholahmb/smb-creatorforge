#!/usr/bin/env python3
"""Synchronise the storyboard to the real voice-over (audio is the master clock).

Subcommands
  words     Normalise any supported alignment/transcript JSON to words.json:
              - ElevenLabs TTS/dialogue with-timestamps (character alignment)
              - ElevenLabs forced alignment / speech-to-text ({"words": [...]})
              - Whisper / faster-whisper JSON (segments[].words[])
              - generic list [{"text"|"word", "start", "end"}]
  retime    Update storyboard scene start/end from word timings (preferred),
            or from the pause map of cf_audio.py (fallback), or scale the
            estimated timing to the audio duration (last resort).
            Tags/labels in narration are ignored when matching.

Usage
  cf_sync.py words 04_audio/voiceover.alignment.json --out 04_audio/words.json
  cf_sync.py retime 07_storyboard/storyboard.json --words 04_audio/words.json --audio 04_audio/voiceover.mp3
  cf_sync.py retime 07_storyboard/storyboard.json --analysis 04_audio/audio_analysis.json
  cf_sync.py retime 07_storyboard/storyboard.json --duration 58.2          # proportional scaling only

The storyboard is updated in place (a .bak copy is kept) unless --out is given.
"""
from __future__ import annotations

import argparse
import difflib
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import (clean_for_speech, config, fail, load_json, media_duration, normalize_token, ok,  # noqa: E402
                       save_json, warn, words)

# ---------------------------------------------------------------------------
# Alignment → words
# ---------------------------------------------------------------------------

def from_char_alignment(al: dict) -> list[dict]:
    chars = al.get("characters") or []
    starts = al.get("character_start_times_seconds") or []
    ends = al.get("character_end_times_seconds") or []
    out: list[dict] = []
    cur, cs, ce = "", None, None
    in_tag = False
    for ch, s, e in zip(chars, starts, ends):
        if ch == "[":
            in_tag = True
        if in_tag:
            if ch == "]":
                in_tag = False
            continue
        if ch.isspace():
            if cur.strip():
                out.append({"text": cur, "start": round(cs, 3), "end": round(ce, 3)})
            cur, cs, ce = "", None, None
            continue
        if cs is None:
            cs = float(s)
        cur += ch
        ce = float(e)
    if cur.strip():
        out.append({"text": cur, "start": round(cs, 3), "end": round(ce, 3)})
    return [w for w in out if any(c.isalnum() for c in w["text"])]


def normalize_alignment(data) -> tuple[list[dict], str]:
    if isinstance(data, list):
        return [{"text": w.get("text") or w.get("word", ""), "start": float(w["start"]), "end": float(w["end"])}
                for w in data if (w.get("text") or w.get("word"))], "generic-list"
    if isinstance(data, dict):
        if "alignment" in data and isinstance(data["alignment"], dict) and data["alignment"].get("characters"):
            return from_char_alignment(data["alignment"]), "elevenlabs-char-alignment"
        if data.get("characters") and data.get("character_start_times_seconds"):
            return from_char_alignment(data), "elevenlabs-char-alignment"
        if "words" in data and isinstance(data["words"], list):
            ws = []
            for w in data["words"]:
                if w.get("type") and w["type"] != "word":
                    continue
                t = (w.get("text") or w.get("word") or "").strip()
                if t and w.get("start") is not None:
                    ws.append({"text": t, "start": float(w["start"]), "end": float(w.get("end", w["start"])),
                               **({"speaker": w.get("speaker_id") or w.get("speaker")} if (w.get("speaker_id") or w.get("speaker")) else {})})
            return ws, "words-list"
        if "segments" in data:
            ws = []
            for seg in data["segments"]:
                for w in seg.get("words", []) or []:
                    t = (w.get("word") or w.get("text") or "").strip()
                    if t:
                        ws.append({"text": t, "start": float(w["start"]), "end": float(w["end"])})
            if ws:
                return ws, "whisper-segments"
            # segment-level only
            return [{"text": s["text"].strip(), "start": float(s["start"]), "end": float(s["end"])} for s in data["segments"]], "whisper-segments-coarse"
    fail("Unrecognised alignment format.")


def cmd_words(args) -> None:
    data = load_json(args.alignment)
    ws, src = normalize_alignment(data)
    if not ws:
        fail("No words found in alignment file.")
    ws.sort(key=lambda w: w["start"])
    out = {"source": src, "audio": args.audio, "duration_s": None, "words": ws}
    if args.audio and Path(args.audio).exists():
        out["duration_s"] = round(media_duration(args.audio), 3)
    save_json(args.out, out)
    ok(f"{len(ws)} words ({src}) → {args.out}; first {ws[0]['start']:.2f}s, last {ws[-1]['end']:.2f}s")

# ---------------------------------------------------------------------------
# Retime
# ---------------------------------------------------------------------------

def scene_tokens(scenes: list[dict]) -> tuple[list[str], list[int]]:
    toks: list[str] = []
    first_idx: list[int] = []
    for sc in scenes:
        first_idx.append(len(toks))
        text = clean_for_speech(sc.get("narration_tagged") or sc.get("narration") or "")
        toks.extend(t for t in (normalize_token(w) for w in words(text)) if t)
    return toks, first_idx


def map_tokens(script: list[str], audio: list[str]) -> dict[int, int]:
    sm = difflib.SequenceMatcher(None, script, audio, autojunk=False)
    mapping: dict[int, int] = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n):
            mapping[a + k] = b + k
    return mapping


def retime_with_words(sb: dict, wdata: dict, duration: float | None) -> tuple[list[float], float]:
    scenes = sb["scenes"]
    aw = wdata["words"]
    audio_tokens = [normalize_token(w["text"]) for w in aw]
    stoks, first = scene_tokens(scenes)
    mapping = map_tokens(stoks, audio_tokens)
    coverage = len(mapping) / max(1, len(stoks))
    if coverage < 0.6:
        warn(f"Only {coverage:.0%} of script words matched the audio transcript. Check the audio matches the approved script.")
    starts: list[float] = []
    for si, idx in enumerate(first):
        t = None
        end_idx = first[si + 1] if si + 1 < len(first) else len(stoks)
        for j in range(idx, end_idx):  # first matched token inside the scene
            if j in mapping:
                t = aw[mapping[j]]["start"]
                # compensate for unmatched leading tokens
                t -= 0.0 if j == idx else min(1.0, 0.25 * (j - idx))
                break
        starts.append(t)
    # fill scenes with no matched words by interpolation
    known = [(i, s) for i, s in enumerate(starts) if s is not None]
    if not known:
        fail("No scene could be matched to the audio words.")
    for i, s in enumerate(starts):
        if s is None:
            prev = max((k for k in known if k[0] < i), default=None, key=lambda k: k[0])
            nxt = min((k for k in known if k[0] > i), default=None, key=lambda k: k[0])
            if prev and nxt:
                starts[i] = prev[1] + (nxt[1] - prev[1]) * (i - prev[0]) / (nxt[0] - prev[0])
            elif prev:
                starts[i] = prev[1] + 1.0 * (i - prev[0])
            else:
                starts[i] = max(0.0, nxt[1] - 1.0 * (nxt[0] - i))
    lead = 0.12
    bounds = [0.0]
    for i in range(1, len(starts)):
        # previous word end before this scene's first word
        prev_end = max((w["end"] for w in aw if w["end"] <= starts[i] + 1e-3), default=starts[i])
        b = max(prev_end, starts[i] - lead) if starts[i] - prev_end < 0.6 else starts[i] - lead
        bounds.append(round(max(bounds[-1] + 0.2, b), 3))
    audio_end = duration or wdata.get("duration_s") or aw[-1]["end"]
    return bounds, float(audio_end)


def retime_with_pauses(sb: dict, analysis: dict) -> tuple[list[float], float]:
    scenes = sb["scenes"]
    duration = analysis["duration_s"]
    lead = analysis.get("leading_silence_s", 0.0)
    speech_end = duration - analysis.get("trailing_silence_s", 0.0)
    lengths = [max(1, len(clean_for_speech(s.get("narration", "")))) for s in scenes]
    total = sum(lengths)
    expected = []
    acc = 0
    for L in lengths[:-1]:
        acc += L
        expected.append(lead + (speech_end - lead) * acc / total)
    cands = [(p["start"] + p["end"]) / 2 for p in analysis.get("pauses", [])]
    bounds = [0.0]
    used = set()
    for e in expected:
        window = max(1.2, (speech_end - lead) / len(scenes) * 0.45)
        best = None
        for idx, c in enumerate(cands):
            if idx in used or c <= bounds[-1] + 0.3:
                continue
            if abs(c - e) <= window and (best is None or abs(c - e) < abs(cands[best] - e)):
                best = idx
        if best is not None:
            used.add(best)
            bounds.append(round(cands[best], 3))
        else:
            bounds.append(round(max(bounds[-1] + 0.3, e), 3))
    return bounds, float(duration)


def retime_scale(sb: dict, duration: float) -> tuple[list[float], float]:
    scenes = sb["scenes"]
    have = all(isinstance(s.get("start"), (int, float)) and isinstance(s.get("end"), (int, float)) for s in scenes)
    if have and scenes[-1]["end"] > 0:
        k = duration / scenes[-1]["end"]
        return [round(s["start"] * k, 3) for s in scenes], duration
    lengths = [max(1, len(clean_for_speech(s.get("narration", "")))) for s in scenes]
    total = sum(lengths)
    bounds, acc = [], 0
    for L in lengths:
        bounds.append(round(duration * acc / total, 3))
        acc += L
    return bounds, duration


def cmd_retime(args) -> None:
    sb_path = Path(args.storyboard)
    sb = load_json(sb_path)
    scenes = sb.get("scenes") or fail("Storyboard has no scenes")
    tail = float(sb.get("audio", {}).get("tail_s", config()["render"]["tail_seconds"]))
    duration = None
    if args.audio:
        duration = media_duration(args.audio)
    elif args.duration:
        duration = args.duration
    if args.words:
        bounds, audio_end = retime_with_words(sb, load_json(args.words), duration)
        source = "alignment"
    elif args.analysis:
        an = load_json(args.analysis)
        bounds, audio_end = retime_with_pauses(sb, an)
        duration = duration or an["duration_s"]
        source = "pauses"
    elif duration:
        bounds, audio_end = retime_scale(sb, duration)
        source = "estimate"
        tail = 0.0
    else:
        fail("Provide --words, --analysis, --audio or --duration")
    end_total = round(audio_end + tail, 3)
    for i, sc in enumerate(scenes):
        sc["start"] = round(bounds[i], 3)
        sc["end"] = round(bounds[i + 1], 3) if i + 1 < len(scenes) else end_total
        sc["duration"] = round(sc["end"] - sc["start"], 3)
        if sc["duration"] < 0.4:
            warn(f"{sc['id']} is only {sc['duration']}s long — merge it with a neighbour or check alignment.")
    sb["timing_source"] = source
    sb.setdefault("audio", {})
    if args.audio:
        sb["audio"]["voiceover"] = args.audio
    sb["audio"]["duration_s"] = round(audio_end, 3)
    sb["audio"]["tail_s"] = tail
    out = Path(args.out) if args.out else sb_path
    if not args.out and sb_path.exists():
        shutil.copy2(sb_path, sb_path.with_suffix(".json.bak"))
    save_json(out, sb)
    ok(f"Retimed {len(scenes)} scenes ({source}) → {out}; total {end_total:.2f}s")
    for sc in scenes:
        print(f"  {sc['id']}: {sc['start']:6.2f} → {sc['end']:6.2f}  ({sc['duration']:.2f}s)  {clean_for_speech(sc.get('narration', ''))[:60]}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("words"); p.add_argument("alignment"); p.add_argument("--out", required=True); p.add_argument("--audio"); p.set_defaults(func=cmd_words)
    p = sub.add_parser("retime"); p.add_argument("storyboard"); p.add_argument("--words"); p.add_argument("--analysis")
    p.add_argument("--audio"); p.add_argument("--duration", type=float); p.add_argument("--out"); p.set_defaults(func=cmd_retime)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
