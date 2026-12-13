#!/usr/bin/env python3
"""Storyboard utilities (Stage 10-11).

Subcommands
  estimate  Fill start/end/duration of every scene from narration length
            (planning estimate before the voice-over exists). Optionally scale
            to a target duration.
  md        Render storyboard.json as a readable Markdown storyboard.
  csv       Export a shot list CSV (for editors / spreadsheets).
  skeleton  Create a storyboard skeleton from a clean script: one scene per
            sentence group (2 sentences by default, `---` lines force breaks).

Usage
  cf_storyboard.py skeleton 03_script/script_clean.md --aspect 9:16 --out 07_storyboard/storyboard.json [--per-scene 2]
  cf_storyboard.py estimate 07_storyboard/storyboard.json --lang id --style energetic [--target 60]
  cf_storyboard.py md 07_storyboard/storyboard.json --out 07_storyboard/storyboard.md
  cf_storyboard.py csv 07_storyboard/storyboard.json --out 07_storyboard/shotlist.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import (clean_for_speech, config, fmt_clock, load_json, ok, read_text, resolve_format,  # noqa: E402
                       save_json, sentences, write_text)
from cf_duration import estimate  # noqa: E402


def cmd_skeleton(args) -> None:
    raw = read_text(args.script)
    blocks = [b.strip() for b in re.split(r"^\s*---+\s*$", raw, flags=re.M) if b.strip()]
    groups: list[str] = []
    for b in blocks:
        sents = sentences(clean_for_speech(b)) if not args.keep_tags else sentences(b)
        for i in range(0, len(sents), args.per_scene):
            groups.append(" ".join(sents[i:i + args.per_scene]))
    w, h = resolve_format(args.aspect)
    sb = {
        "schema_version": "1.0",
        "project_slug": args.slug or "",
        "timing_source": "estimate",
        "format": {"aspect_ratio": args.aspect, "width": w, "height": h, "fps": config()["render"]["fps"]},
        "audio": {"voiceover": None, "duration_s": None, "tail_s": config()["render"]["tail_seconds"],
                  "music": None, "music_direction": ""},
        "defaults": {"transition": config()["render"]["default_transition"], "camera": config()["render"]["default_camera"]},
        "scenes": [],
    }
    for i, g in enumerate(groups, 1):
        sb["scenes"].append({
            "id": f"S{i:02d}", "narration": g, "purpose": "", "setting": "",
            "camera": {"shot": "", "move": "ken_burns", "intensity": 0.08},
            "layers": [], "characters": [], "props": [], "foreground": [],
            "character_movement": "", "environment_motion": "",
            "transition_in": {"type": "fade", "duration": 0.35} if i > 1 else {"type": "cut", "duration": 0},
            "on_screen_text": None, "sfx": [], "music_cue": "", "notes": "",
        })
    save_json(args.out, sb)
    ok(f"Skeleton with {len(groups)} scenes → {args.out}. Fill purpose, setting, layers, camera, sfx, transitions.")


def cmd_estimate(args) -> None:
    sb = load_json(args.storyboard)
    scenes = sb["scenes"]
    durs = []
    for sc in scenes:
        est = estimate(sc.get("narration_tagged") or sc.get("narration", ""), args.lang, args.style)
        durs.append(max(args.min_scene, est["estimate_seconds"]))
    total = sum(durs)
    if args.target:
        k = args.target / total
        durs = [d * k for d in durs]
    t = 0.0
    for sc, d in zip(scenes, durs):
        sc["start"] = round(t, 2)
        t += d
        sc["end"] = round(t, 2)
        sc["duration"] = round(d, 2)
    sb["timing_source"] = "estimate"
    sb.setdefault("audio", {})["duration_s"] = round(t, 2)
    save_json(args.storyboard, sb)
    ok(f"Estimated {len(scenes)} scenes, total {t:.1f}s{' (scaled to target)' if args.target else ''}. "
       "Timing is provisional until the real voice-over is synced (cf_sync.py retime).")


def _layers_summary(sc: dict, role_filter: set[str] | None = None) -> str:
    out = []
    for L in sc.get("layers", []):
        if role_filter and L.get("role") not in role_filter:
            continue
        bits = [L["asset_id"]]
        if L.get("enter"):
            bits.append(f"in:{L['enter'].get('type')}")
        if L.get("idle"):
            bits.append(f"idle:{L['idle'] if isinstance(L['idle'], str) else L['idle'].get('type')}")
        if L.get("exit"):
            bits.append(f"out:{L['exit'].get('type')}")
        out.append(" ".join(bits))
    return "; ".join(out) or "-"


def _txt(v) -> str:
    if v is None:
        return "-"
    if isinstance(v, dict):
        return v.get("text") or v.get("type") or json.dumps(v, ensure_ascii=False)
    if isinstance(v, list):
        return ", ".join(_txt(x) for x in v) or "-"
    return str(v) or "-"


def cmd_md(args) -> None:
    sb = load_json(args.storyboard)
    f = sb.get("format", {})
    a = sb.get("audio", {})
    lines = [f"# Storyboard — {sb.get('project_slug', '')}", "",
             f"Format {f.get('aspect_ratio')} {f.get('width')}x{f.get('height')} @ {f.get('fps')}fps | timing: **{sb.get('timing_source')}** | "
             f"audio: {a.get('voiceover') or '(belum ada)'} {a.get('duration_s') or ''}s", ""]
    if a.get("music_direction"):
        lines += [f"Musik: {_txt(a.get('music_direction'))}", ""]
    for sc in sb["scenes"]:
        st, en = sc.get("start"), sc.get("end")
        tc = f"{fmt_clock(st)}–{fmt_clock(en)} ({sc.get('duration', 0):.1f}s)" if isinstance(st, (int, float)) and isinstance(en, (int, float)) else "(belum ditentukan)"
        cam = sc.get("camera", {})
        chars = "; ".join(f"{c.get('id')}: {c.get('expression', '')}/{c.get('action', '')}" for c in sc.get("characters", [])) or "-"
        sfx = "; ".join(f"{s.get('description') or Path(s.get('file', '')).name}@{s.get('at', 0)}s" for s in sc.get("sfx", [])) or "-"
        lines += [
            f"## {sc['id']} · {tc}",
            f"> {sc.get('narration', '')}", "",
            f"- **Tujuan:** {sc.get('purpose') or '-'}  ",
            f"- **Setting:** {sc.get('setting') or '-'}  ",
            f"- **Background:** {_layers_summary(sc, {'background', 'midground'})}  ",
            f"- **Karakter (aset):** {_layers_summary(sc, {'character'})}  ",
            f"- **Ekspresi/aksi:** {chars}  ",
            f"- **Props/foreground/FX:** {_layers_summary(sc, {'prop', 'foreground', 'vfx', 'atmosphere', 'diagram'})}  ",
            f"- **Kamera:** {cam.get('shot') or '-'} · {cam.get('move') or '-'} ({cam.get('intensity', '')})  ",
            f"- **Gerak karakter:** {sc.get('character_movement') or '-'} · **Gerak lingkungan:** {sc.get('environment_motion') or '-'}  ",
            f"- **Transisi masuk:** {_txt(sc.get('transition_in'))} · **Teks layar:** {_txt(sc.get('on_screen_text'))}  ",
            f"- **SFX:** {sfx} · **Musik:** {sc.get('music_cue') or '-'}  ",
        ]
        if sc.get("notes"):
            lines.append(f"- **Catatan:** {sc['notes']}")
        lines.append("")
    text = "\n".join(lines)
    if args.out:
        write_text(args.out, text)
        ok(f"Saved {args.out}")
    else:
        print(text)


def cmd_csv(args) -> None:
    sb = load_json(args.storyboard)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["scene_id", "start", "end", "duration", "narration", "purpose", "setting", "background", "characters_assets",
                    "expression_action", "props_fx", "camera_shot", "camera_move", "character_movement", "environment_motion",
                    "transition_in", "on_screen_text", "sfx", "music_cue", "notes"])
        for sc in sb["scenes"]:
            cam = sc.get("camera", {})
            w.writerow([sc["id"], sc.get("start"), sc.get("end"), sc.get("duration"), sc.get("narration", ""), sc.get("purpose", ""),
                        sc.get("setting", ""), _layers_summary(sc, {"background", "midground"}), _layers_summary(sc, {"character"}),
                        "; ".join(f"{c.get('id')}:{c.get('expression', '')}/{c.get('action', '')}" for c in sc.get("characters", [])),
                        _layers_summary(sc, {"prop", "foreground", "vfx", "atmosphere", "diagram"}), cam.get("shot", ""), cam.get("move", ""),
                        sc.get("character_movement", ""), sc.get("environment_motion", ""), _txt(sc.get("transition_in")),
                        _txt(sc.get("on_screen_text")), "; ".join(s.get("description", "") for s in sc.get("sfx", [])), sc.get("music_cue", ""),
                        sc.get("notes", "")])
    ok(f"Shot list → {out}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("skeleton"); p.add_argument("script"); p.add_argument("--aspect", default="9:16"); p.add_argument("--out", required=True)
    p.add_argument("--per-scene", type=int, default=2); p.add_argument("--slug"); p.add_argument("--keep-tags", action="store_true"); p.set_defaults(func=cmd_skeleton)
    p = sub.add_parser("estimate"); p.add_argument("storyboard"); p.add_argument("--lang", default="id"); p.add_argument("--style", default="default")
    p.add_argument("--target", type=float); p.add_argument("--min-scene", type=float, default=1.2); p.set_defaults(func=cmd_estimate)
    p = sub.add_parser("md"); p.add_argument("storyboard"); p.add_argument("--out"); p.set_defaults(func=cmd_md)
    p = sub.add_parser("csv"); p.add_argument("storyboard"); p.add_argument("--out", required=True); p.set_defaults(func=cmd_csv)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
