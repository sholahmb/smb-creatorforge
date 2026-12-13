#!/usr/bin/env python3
"""Voice-over script tools for the ElevenLabs Voice-over Director (Stage 6).

Subcommands
  clean     Tagged script → Clean Script (no audio tags / SSML). Keeps speaker
            labels unless --no-speakers (use --no-speakers for captions).
  check     Validate a tagged script for a target model: tag support, tag density,
            SSML breaks, character limit, numbers written as digits, ALL-CAPS use,
            speaker label format.
  convert   Convert a v3/v4-style tagged script for a model without audio-tag
            support (e.g. eleven_multilingual_v2): pause tags → <break>, other
            tags removed. Or the reverse (--to eleven_v3) which removes <break>.
  dialogue  Multi-speaker script → JSON body for the ElevenLabs Text to Dialogue
            API ({"inputs":[{"text","voice_id"}]}) and per-speaker text files.
            Speaker labels are never part of the spoken text.
  chunk     Split a long script into request-sized chunks at paragraph/sentence
            boundaries (for models with per-request character limits).
  stats     Characters, words, estimated duration and estimated credits.

Usage
  cf_voice.py clean   script_elevenlabs.txt [--no-speakers] [--out script_clean.md]
  cf_voice.py check   script_elevenlabs.txt --model eleven_v3
  cf_voice.py convert script_elevenlabs.txt --to eleven_multilingual_v2 --out script_v2.txt
  cf_voice.py dialogue script_elevenlabs.txt --voices KANCIL=voiceid1,BUAYA=voiceid2,NARATOR=voiceid3 --out dialogue.json
  cf_voice.py chunk   script.txt --max-chars 4500 --outdir chunks/
  cf_voice.py stats   script_elevenlabs.txt --model eleven_v3 [--lang id --style energetic]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import (AUDIO_TAG_RE, SSML_BREAK_RE, clean_for_speech, config, fail, find_audio_tags, ok,  # noqa: E402
                       parse_speaker_blocks, read_text, save_json, sentences, strip_audio_tags, warn, word_count,
                       write_text)
from cf_duration import estimate  # noqa: E402

PAUSE_MAP = {"pause": 0.6, "short pause": 0.35, "long pause": 1.0, "beat": 0.4}


def model_info(model: str) -> dict:
    models = config("elevenlabs_models")["models"]
    if model not in models:
        warn(f"Model '{model}' is not in config/elevenlabs_models.json — assuming audio tags supported, 5000-char limit. Verify with cf_elevenlabs.py models.")
        return {"label": model, "audio_tags": True, "ssml_break": False, "max_chars": 5000, "credits_per_char": 1.0, "status": "unknown"}
    return models[model]


def cmd_clean(args) -> None:
    raw = read_text(args.file)
    if args.no_speakers:
        out = clean_for_speech(raw)
    else:
        blocks = parse_speaker_blocks(raw)
        parts = []
        for b in blocks:
            body = strip_audio_tags(b["text"])
            parts.append(f"{b['speaker']}: {body}" if b["speaker"] else body)
        out = "\n\n".join(p for p in parts if p.strip())
    if args.out:
        write_text(args.out, out + "\n")
        ok(f"Clean script → {args.out}")
    else:
        print(out)


def check_script(raw: str, model: str) -> dict:
    info = model_info(model)
    issues: list[dict] = []

    def add(level: str, msg: str) -> None:
        issues.append({"level": level, "message": msg})

    tags = find_audio_tags(raw)
    spoken_raw = "\n".join(b["text"] for b in parse_speaker_blocks(raw))
    chars = len(spoken_raw)
    clean = clean_for_speech(raw)
    n_words = word_count(clean) or 1
    breaks = SSML_BREAK_RE.findall(raw)

    if tags and not info.get("audio_tags"):
        add("error", f"{len(tags)} audio tag(s) found but {model} does not interpret audio tags (they may be read aloud). Run: cf_voice.py convert --to {model}")
    if breaks and not info.get("ssml_break"):
        add("error", f"{len(breaks)} <break> tag(s) found but {model} does not support SSML breaks. Use punctuation, ellipses or [pause] instead.")
    for b in breaks:
        val = float(b[0]) / (1000 if b[1].lower() == "ms" else 1)
        if val > 3:
            add("warn", f"<break> of {val}s exceeds the commonly supported 3s maximum.")
    if len(breaks) > 10:
        add("warn", f"{len(breaks)} break tags: many breaks can cause instability/artifacts. Prefer punctuation.")
    if info.get("max_chars") and chars > info["max_chars"]:
        add("error", f"{chars} characters exceeds {model} per-request limit ({info['max_chars']}). Use: cf_voice.py chunk --max-chars {int(info['max_chars'] * 0.9)}")
    guide = config("elevenlabs_models")["tag_guidance"]
    density = len(tags) / n_words * 100
    turns = [b for b in parse_speaker_blocks(raw) if b["text"].strip()]
    multi = len({b["speaker"] for b in turns if b["speaker"]}) > 1
    if info.get("audio_tags"):
        if multi:
            # dialogue: one emotional cue per speaker turn is normal; more than that is over-direction
            if len(tags) > len(turns) * 1.5:
                add("warn", f"{len(tags)} tags for {len(turns)} speaker turns — more than ~1 per turn sounds over-directed.")
        elif density > guide["max_tags_per_100_words"]:
            add("warn", f"Tag density {density:.1f} per 100 words is high (guide ≤{guide['max_tags_per_100_words']}). Tag only emotional turns, not every sentence.")
    # consecutive sentences starting with tags
    lines = [s for s in re.split(r"(?<=[.!?…])\s+|\n", raw) if s.strip()]
    streak = best = 0
    for s in lines:
        if s.strip().startswith("["):
            streak += 1
            best = max(best, streak)
        else:
            streak = 0
    if best >= guide["warn_consecutive_sentences_with_tags"]:
        add("warn", f"{best} consecutive sentences start with a tag — feels mechanical. Let neutral lines breathe.")
    # stacked tags
    if re.search(r"\]\s*\[[^\]]+\]\s*\[", raw):
        add("warn", "Three or more tags stacked together; keep at most two per moment.")
    # numbers and symbols
    nums = re.findall(r"\b\d[\d.,:/%]*\b", clean)
    if nums:
        add("info", f"Digits found ({', '.join(nums[:8])}). Write numbers, units and abbreviations as they should be spoken.")
    caps = [w for w in re.findall(r"\b[A-Z]{3,}\b", clean) if w not in {"SPEAKER"}]
    if len(caps) > max(3, n_words // 60):
        add("warn", f"{len(caps)} ALL-CAPS words. Capitals add emphasis in v3; use sparingly. Acronyms may need spelling out (A-I, Es-Em-A).")
    blocks = parse_speaker_blocks(raw)
    speakers = sorted({b["speaker"] for b in blocks if b["speaker"]})
    for b in blocks:
        if b["speaker"] and re.search(r"^\s*(SPEAKER\s*:)", b["text"], re.I | re.M):
            add("error", "Speaker label found inside spoken text — labels must be on their own line.")
    if any(re.search(r"\b(SPEAKER|NARATOR|NARRATOR)\s*:", b["text"]) for b in blocks):
        add("error", "A speaker label is embedded in a spoken line and would be read aloud.")
    unknown_style = [t for t in tags if len(t.split()) > 5]
    if unknown_style:
        add("info", f"Long tags may be read literally: {unknown_style[:3]}")
    est = estimate(raw, "id", "default")
    return {
        "model": model, "model_status": info.get("status"), "characters": chars, "max_chars": info.get("max_chars"),
        "words": n_words, "tags": len(tags), "unique_tags": sorted(set(t.lower() for t in tags)),
        "tag_density_per_100_words": round(density, 1), "breaks": len(breaks), "speakers": speakers,
        "estimated_credits": round(chars * float(info.get("credits_per_char", 1.0))),
        "estimated_seconds": est["estimate_seconds"], "issues": issues,
    }


def cmd_check(args) -> None:
    rep = check_script(read_text(args.file), args.model)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(f"Model: {rep['model']} ({rep['model_status']}) | chars {rep['characters']}/{rep['max_chars']} | words {rep['words']} | "
              f"tags {rep['tags']} ({rep['tag_density_per_100_words']}/100 kata) | ±{rep['estimated_seconds']} dtk | ±{rep['estimated_credits']} kredit")
        if rep["speakers"]:
            print(f"Speakers: {', '.join(rep['speakers'])}")
        if rep["unique_tags"]:
            print(f"Tags: {', '.join(rep['unique_tags'])}")
        for i in rep["issues"]:
            print(f"  [{i['level']}] {i['message']}")
        if not rep["issues"]:
            print("  [ok] No issues found.")
    if any(i["level"] == "error" for i in rep["issues"]):
        sys.exit(2)


def cmd_convert(args) -> None:
    raw = read_text(args.file)
    target = model_info(args.to)
    if target.get("audio_tags"):
        out = SSML_BREAK_RE.sub(lambda m: " … " if float(m.group(1)) >= 0.5 else ", ", raw)
    else:
        def repl(m: re.Match) -> str:
            tag = m.group(1).strip().lower()
            if tag in PAUSE_MAP and target.get("ssml_break"):
                return f'<break time="{PAUSE_MAP[tag]}s" />'
            if tag in PAUSE_MAP:
                return "…"
            return ""
        out = AUDIO_TAG_RE.sub(repl, raw)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = "\n".join(line.strip() for line in out.splitlines())
    if args.out:
        write_text(args.out, out.strip() + "\n")
        ok(f"Converted for {args.to} → {args.out}")
    else:
        print(out)


def cmd_dialogue(args) -> None:
    raw = read_text(args.file)
    blocks = parse_speaker_blocks(raw)
    voice_map = {}
    for pair in (args.voices or "").split(","):
        if "=" in pair:
            k, v = pair.split("=", 1)
            voice_map[k.strip().upper()] = v.strip()
    narrator = (args.narrator or "NARATOR").upper()
    inputs = []
    missing = set()
    for b in blocks:
        spk = b["speaker"] or narrator
        text = b["text"].strip()
        if not text:
            continue
        vid = voice_map.get(spk)
        if not vid:
            missing.add(spk)
        inputs.append({"speaker": spk, "text": text, "voice_id": vid or f"<VOICE_ID_{spk}>"})
    body = {"model_id": args.model, "inputs": [{"text": i["text"], "voice_id": i["voice_id"]} for i in inputs]}
    meta = {"speakers": sorted({i["speaker"] for i in inputs}), "turns": len(inputs), "request_body": body,
            "turn_map": [{"index": n, "speaker": i["speaker"], "chars": len(i["text"])} for n, i in enumerate(inputs)]}
    if args.out:
        save_json(args.out, meta)
        ok(f"Dialogue request → {args.out} ({len(inputs)} turns, speakers: {', '.join(meta['speakers'])})")
        outdir = Path(args.out).with_suffix("")
        outdir.mkdir(parents=True, exist_ok=True)
        by_spk: dict[str, list[str]] = {}
        for n, i in enumerate(inputs):
            by_spk.setdefault(i["speaker"], []).append(f"# turn {n:03d}\n{i['text']}")
        for spk, chunks in by_spk.items():
            write_text(outdir / f"{spk}.txt", "\n\n".join(chunks) + "\n")
        ok(f"Per-speaker scripts → {outdir}/")
    else:
        print(json.dumps(meta, ensure_ascii=False, indent=2))
    if missing:
        warn(f"No voice_id for: {', '.join(sorted(missing))}. Pass --voices NAME=voice_id,... (list voices: cf_elevenlabs.py voices)")


def chunk_text(raw: str, max_chars: int) -> list[str]:
    paras = [p.strip() for p in re.split(r"\n\s*\n", raw) if p.strip()]
    chunks: list[str] = []
    cur = ""
    for p in paras:
        pieces = [p] if len(p) <= max_chars else sentences(p)
        for piece in pieces:
            if len(piece) > max_chars:
                fail(f"A single sentence is longer than {max_chars} characters; split it manually.")
            sep = "\n\n" if cur else ""
            if len(cur) + len(sep) + len(piece) > max_chars:
                chunks.append(cur)
                cur = piece
            else:
                cur = cur + sep + piece
    if cur:
        chunks.append(cur)
    return chunks


def cmd_chunk(args) -> None:
    chunks = chunk_text(read_text(args.file), args.max_chars)
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    for i, c in enumerate(chunks, 1):
        write_text(out / f"chunk_{i:02d}.txt", c + "\n")
    ok(f"{len(chunks)} chunk(s) → {out}/ (max {max(len(c) for c in chunks)} chars). Keep the same voice, model and settings for every chunk; "
       f"use previous_text/next_text request fields where supported for smoother joins.")


def cmd_stats(args) -> None:
    raw = read_text(args.file)
    info = model_info(args.model)
    est = estimate(raw, args.lang, args.style)
    chars = len("\n".join(b["text"] for b in parse_speaker_blocks(raw)))
    print(json.dumps({"model": args.model, "characters_sent": chars, "estimated_credits": round(chars * float(info.get("credits_per_char", 1))),
                      "credits_note": "Estimasi; tarif kredit tergantung paket & model. Cek dashboard ElevenLabs.",
                      **est}, ensure_ascii=False, indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("clean"); p.add_argument("file"); p.add_argument("--no-speakers", action="store_true"); p.add_argument("--out"); p.set_defaults(func=cmd_clean)
    p = sub.add_parser("check"); p.add_argument("file"); p.add_argument("--model", default=config("elevenlabs_models")["default_expressive_model"]); p.add_argument("--json", action="store_true"); p.set_defaults(func=cmd_check)
    p = sub.add_parser("convert"); p.add_argument("file"); p.add_argument("--to", required=True); p.add_argument("--out"); p.set_defaults(func=cmd_convert)
    p = sub.add_parser("dialogue"); p.add_argument("file"); p.add_argument("--voices"); p.add_argument("--narrator", default="NARATOR"); p.add_argument("--model", default="eleven_v3"); p.add_argument("--out"); p.set_defaults(func=cmd_dialogue)
    p = sub.add_parser("chunk"); p.add_argument("file"); p.add_argument("--max-chars", type=int, default=4500); p.add_argument("--outdir", required=True); p.set_defaults(func=cmd_chunk)
    p = sub.add_parser("stats"); p.add_argument("file"); p.add_argument("--model", default="eleven_v3"); p.add_argument("--lang", default="id"); p.add_argument("--style", default="default"); p.set_defaults(func=cmd_stats)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
