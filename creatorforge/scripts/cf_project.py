#!/usr/bin/env python3
"""CreatorForge project state manager.

The project.json file is the single source of truth for decisions the user has
already made, so the skill never asks for them again.

Usage:
  cf_project.py init  --title "Kancil dan Buaya" [--root DIR] [--mode guided|quick|autopilot]
                      [--language id] [--country ID] [--input-type theme] [--input "raw user input"]
  cf_project.py set    PROJECT_DIR key.path=value [key.path=value ...]   (values parsed as JSON when possible)
  cf_project.py get    PROJECT_DIR [key.path]
  cf_project.py stage  PROJECT_DIR --complete N [--current M]
  cf_project.py approve PROJECT_DIR WHAT [--note "..."]
  cf_project.py note   PROJECT_DIR "text"
  cf_project.py status PROJECT_DIR

Examples:
  cf_project.py set ./creatorforge-projects/kancil-buaya decisions.duration_s=60 decisions.aspect_ratio='"9:16"'
  cf_project.py set P decisions.platforms='["youtube_shorts","tiktok"]'
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import (config, fail, load_json, md_table, now_iso, ok, save_json,  # noqa: E402
                       slugify, today)

STAGES = {
    0: "Setup & mode",
    1: "Idea exploration & deep research",
    2: "Content opportunity & recommendations",
    3: "Creative direction",
    4: "Scriptwriting",
    5: "Humanizer",
    6: "Voice-over direction (ElevenLabs)",
    7: "Art direction",
    8: "Character consistency",
    9: "Visual assets & image prompts",
    10: "Storyboard & scene design",
    11: "Motion design",
    12: "Audio analysis & synchronization",
    13: "Video production",
    14: "Subtitles & captions",
    15: "Thumbnail",
    16: "SEO & publishing",
    17: "Quality assurance",
    18: "Delivery package",
}

GATES = {
    "concept": "Pilih konsep (Stage 2)",
    "creative_config": "Konfirmasi konfigurasi kreatif (Stage 3)",
    "script": "Setujui naskah (Stage 4-6)",
    "art_style": "Pilih art style (Stage 7)",
    "visual_plan": "Setujui character bible & daftar aset (Stage 8-9)",
    "storyboard": "Setujui storyboard (Stage 10-11)",
    "audio": "Audio voice-over final tersedia (Stage 12)",
    "render": "Setujui render final / biaya render (Stage 13)",
    "publish": "Setujui paket publikasi (Stage 16-17)",
}

# Gates that pause the flow in each mode. Mandatory gates (cost approval, external access,
# required audio input) are enforced by SKILL.md in every mode, not listed here.
MODE_GATES = {
    "guided": ["concept", "creative_config", "script", "art_style", "visual_plan", "storyboard", "audio", "render", "publish"],
    "quick": ["concept", "audio"],
    "autopilot": ["audio"],
}


def _parse_value(raw: str):
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def _set_path(data: dict, dotted: str, value) -> None:
    node = data
    parts = dotted.split(".")
    for p in parts[:-1]:
        if p not in node or not isinstance(node[p], dict):
            node[p] = {}
        node = node[p]
    node[parts[-1]] = value


def _get_path(data: dict, dotted: str):
    node = data
    for p in dotted.split("."):
        if isinstance(node, dict) and p in node:
            node = node[p]
        else:
            return None
    return node


def project_file(pdir: str | Path) -> Path:
    p = Path(pdir)
    if p.is_file() and p.name == "project.json":
        return p
    return p / "project.json"


def load_project(pdir: str | Path) -> dict:
    pf = project_file(pdir)
    if not pf.exists():
        fail(f"project.json not found in {pdir}. Run: cf_project.py init --title ...")
    return load_json(pf)


def save_project(pdir: str | Path, data: dict) -> None:
    data.setdefault("project", {})["updated_at"] = now_iso()
    save_json(project_file(pdir), data)


def cmd_init(args) -> None:
    slug = args.slug or slugify(args.title)
    root = Path(args.root).expanduser()
    pdir = root / slug
    if (pdir / "project.json").exists() and not args.force:
        fail(f"Project already exists: {pdir} (use --force to overwrite project.json)")
    for d in config()["project_dirs"]:
        (pdir / d).mkdir(parents=True, exist_ok=True)
    mode = args.mode
    data = {
        "schema_version": "1.0",
        "project": {
            "id": f"cf-{today().replace('-', '')}-{slug}"[:90],
            "slug": slug,
            "title": args.title,
            "created_at": now_iso(),
            "updated_at": now_iso(),
        },
        "mode": mode,
        "language": args.language,
        "locale": {"country": args.country, "region_note": ""},
        "input": {"type": args.input_type, "raw": args.input or args.title},
        "stage": {
            "current": 1,
            "completed": [0],
            "gates": {g: ("pending" if g in MODE_GATES[mode] else "auto") for g in GATES},
        },
        "decisions": {
            "concept": None,
            "narrative_style": None,
            "audience": None,
            "platforms": None,
            "duration_s": None,
            "aspect_ratio": None,
            "goal": None,
            "story_structure": None,
            "art_style": None,
            "voice": None,
            "music": None,
        },
        "tools": {
            "web_search": None,
            "image_generation": None,
            "tts": None,
            "video_render": None,
            "notes": "Isi saat Stage 0 setelah mengecek tool/connector yang benar-benar tersedia.",
        },
        "files": {},
        "approvals": [],
        "notes": [],
        "history": [{"at": now_iso(), "event": "init", "mode": mode}],
    }
    save_json(pdir / "project.json", data)
    ok(f"Project created: {pdir}")
    print(json.dumps({"project_dir": str(pdir), "slug": slug, "mode": mode}, ensure_ascii=False))


def cmd_set(args) -> None:
    data = load_project(args.project)
    for pair in args.pairs:
        if "=" not in pair:
            fail(f"Expected key=value, got {pair!r}")
        key, raw = pair.split("=", 1)
        value = _parse_value(raw)
        _set_path(data, key.strip(), value)
        data.setdefault("history", []).append({"at": now_iso(), "event": "set", "key": key.strip()})
        if key.strip() == "mode":
            if value not in MODE_GATES:
                fail("mode must be guided, quick or autopilot")
            gates = data["stage"].setdefault("gates", {})
            for g in GATES:
                if gates.get(g) in ("pending", "auto"):
                    gates[g] = "pending" if g in MODE_GATES[value] else "auto"
    save_project(args.project, data)
    ok(f"Updated {len(args.pairs)} field(s) in {project_file(args.project)}")


def cmd_get(args) -> None:
    data = load_project(args.project)
    value = _get_path(data, args.key) if args.key else data
    print(json.dumps(value, ensure_ascii=False, indent=2))


def cmd_stage(args) -> None:
    data = load_project(args.project)
    st = data.setdefault("stage", {})
    done = set(st.get("completed", []))
    for n in args.complete or []:
        done.add(int(n))
    st["completed"] = sorted(done)
    if args.current is not None:
        st["current"] = int(args.current)
    elif args.complete:
        st["current"] = min(18, max(done) + 1)
    data.setdefault("history", []).append({"at": now_iso(), "event": "stage", "completed": args.complete, "current": st["current"]})
    save_project(args.project, data)
    ok(f"Stage now {st['current']} ({STAGES.get(st['current'], '?')}); completed {st['completed']}")


def cmd_approve(args) -> None:
    data = load_project(args.project)
    data.setdefault("approvals", []).append({"what": args.what, "at": now_iso(), "note": args.note or ""})
    gates = data.setdefault("stage", {}).setdefault("gates", {})
    if args.what in gates:
        gates[args.what] = "approved"
    save_project(args.project, data)
    ok(f"Approval recorded: {args.what}")


def cmd_note(args) -> None:
    data = load_project(args.project)
    data.setdefault("notes", []).append(f"{today()}: {args.text}")
    save_project(args.project, data)
    ok("Note saved")


def cmd_status(args) -> None:
    data = load_project(args.project)
    pdir = project_file(args.project).parent
    st = data.get("stage", {})
    print(f"# {data['project']['title']}  ({data['project']['slug']})")
    print(f"Mode: {data.get('mode')} | Bahasa: {data.get('language')} | Stage: {st.get('current')} - {STAGES.get(st.get('current'), '?')}")
    print()
    rows = []
    for n, name in STAGES.items():
        mark = "done" if n in st.get("completed", []) else ("current" if n == st.get("current") else "")
        rows.append([n, name, mark])
    print(md_table(["#", "Stage", "Status"], rows))
    print()
    print(md_table(["Gate", "Arti", "Status"], [[g, GATES[g], st.get("gates", {}).get(g, "-")] for g in GATES]))
    print()
    dec = data.get("decisions", {})
    print(md_table(["Keputusan", "Nilai"], [[k, json.dumps(v, ensure_ascii=False) if v is not None else "-"] for k, v in dec.items()]))
    print()
    key_files = [
        "01_research/research_report.md", "02_concepts/concepts.json", "03_script/script_clean.md",
        "03_script/script_elevenlabs.txt", "03_script/voice_direction.md", "05_visual/style_bible.md",
        "05_visual/character_bible.md", "05_visual/asset_manifest.json", "07_storyboard/storyboard.json",
        "04_audio/words.json", "08_video/final.mp4", "09_subtitles/captions.srt", "11_publishing/publishing_kit.md",
        "12_qa/qa_report.md",
    ]
    print(md_table(["File", "Ada?"], [[f, "ya" if (pdir / f).exists() else "-"] for f in key_files]))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init")
    p.add_argument("--title", required=True)
    p.add_argument("--slug")
    p.add_argument("--root", default="./creatorforge-projects")
    p.add_argument("--mode", default="guided", choices=list(MODE_GATES))
    p.add_argument("--language", default="id")
    p.add_argument("--country", default="ID")
    p.add_argument("--input-type", default="theme")
    p.add_argument("--input")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("set")
    p.add_argument("project")
    p.add_argument("pairs", nargs="+")
    p.set_defaults(func=cmd_set)

    p = sub.add_parser("get")
    p.add_argument("project")
    p.add_argument("key", nargs="?")
    p.set_defaults(func=cmd_get)

    p = sub.add_parser("stage")
    p.add_argument("project")
    p.add_argument("--complete", nargs="*", type=int)
    p.add_argument("--current", type=int)
    p.set_defaults(func=cmd_stage)

    p = sub.add_parser("approve")
    p.add_argument("project")
    p.add_argument("what")
    p.add_argument("--note")
    p.set_defaults(func=cmd_approve)

    p = sub.add_parser("note")
    p.add_argument("project")
    p.add_argument("text")
    p.set_defaults(func=cmd_note)

    p = sub.add_parser("status")
    p.add_argument("project")
    p.set_defaults(func=cmd_status)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
