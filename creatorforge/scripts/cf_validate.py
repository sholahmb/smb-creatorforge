#!/usr/bin/env python3
"""Validate CreatorForge JSON files against schemas + cross-file consistency.

Usage
  cf_validate.py FILE [--type project|concepts|storyboard|asset_manifest|seo|words]
  cf_validate.py --project PROJECT_DIR          # validate every known file + cross-checks

Cross-checks (project mode)
  - storyboard scenes are contiguous (no gaps/overlaps), ids unique, durations sane
  - every storyboard layer asset_id exists in the asset manifest
  - characters referenced in scenes exist in manifest.characters
  - storyboard aspect ratio matches project.json decision
  - storyboard total duration vs project target duration (±15%)
  - voice-over duration vs storyboard audio.duration_s (after sync)
Exit code: 0 ok, 1 warnings only (with --strict), 2 errors.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import config, load_json, load_schema, media_duration, validate_schema, which  # noqa: E402

KNOWN = {
    "project.json": "project",
    "02_concepts/concepts.json": "concepts",
    "07_storyboard/storyboard.json": "storyboard",
    "05_visual/asset_manifest.json": "asset_manifest",
    "11_publishing/seo.json": "seo",
    "04_audio/words.json": "words",
}


def guess_type(path: Path) -> str | None:
    n = path.name
    for key in ("project", "concepts", "storyboard", "asset_manifest", "seo", "words"):
        if key.replace("_", "") in n.replace("_", "") or (key == "asset_manifest" and "manifest" in n):
            return key
    return None


def check_storyboard(sb: dict) -> tuple[list[str], list[str]]:
    errs, warns = [], []
    ids = [s.get("id") for s in sb.get("scenes", [])]
    for d in {i for i in ids if ids.count(i) > 1}:
        errs.append(f"duplicate scene id {d}")
    prev_end = None
    for s in sb.get("scenes", []):
        st, en = s.get("start"), s.get("end")
        if isinstance(st, (int, float)) and isinstance(en, (int, float)):
            if en <= st:
                errs.append(f"{s['id']}: end ≤ start")
            if prev_end is not None and abs(st - prev_end) > 0.05:
                (errs if st < prev_end - 0.05 else warns).append(f"{s['id']}: starts at {st} but previous scene ends at {prev_end} ({'overlap' if st < prev_end else 'gap'})")
            if en - st > 12:
                warns.append(f"{s['id']}: {en - st:.1f}s is long for short-form — consider splitting or adding motion beats")
            if en - st < 0.6:
                warns.append(f"{s['id']}: {en - st:.2f}s may be too short to read")
            prev_end = en
        if not s.get("layers"):
            warns.append(f"{s['id']}: no layers (renders as solid colour)")
        elif not any(L.get("role") == "background" for L in s["layers"]):
            warns.append(f"{s['id']}: no background layer")
        if re.search(r"\[[^\]]+\]", s.get("narration", "")):
            warns.append(f"{s['id']}: narration contains audio tags; keep tags in narration_tagged")
    return errs, warns


def cross_checks(root: Path) -> tuple[list[str], list[str]]:
    errs, warns = [], []
    proj = load_json(root / "project.json") if (root / "project.json").exists() else {}
    sbp = root / "07_storyboard/storyboard.json"
    manp = root / "05_visual/asset_manifest.json"
    sb = load_json(sbp) if sbp.exists() else None
    man = load_json(manp) if manp.exists() else None
    if sb:
        e, w = check_storyboard(sb)
        errs += e
        warns += w
        dec = proj.get("decisions", {}) if proj else {}
        if dec.get("aspect_ratio") and sb.get("format", {}).get("aspect_ratio") != dec["aspect_ratio"]:
            errs.append(f"storyboard aspect {sb['format'].get('aspect_ratio')} ≠ project decision {dec['aspect_ratio']}")
        scenes = sb.get("scenes", [])
        if scenes and isinstance(scenes[-1].get("end"), (int, float)) and dec.get("duration_s"):
            tot = scenes[-1]["end"]
            if abs(tot - dec["duration_s"]) > dec["duration_s"] * 0.15:
                warns.append(f"storyboard total {tot:.1f}s vs target {dec['duration_s']}s (>15% off)")
            plats = dec.get("platforms") or []
            pspec = config("platforms")["platforms"]
            for p in plats:
                if p in pspec and tot > pspec[p]["max_duration_s"]:
                    errs.append(f"{tot:.0f}s exceeds {pspec[p]['label']} max {pspec[p]['max_duration_s']}s")
        vo = sb.get("audio", {}).get("voiceover")
        if vo and (root / vo).exists() and which("ffprobe"):
            d = media_duration(root / vo)
            exp = sb.get("audio", {}).get("duration_s")
            if exp and abs(d - exp) > config()["audio"]["sync_tolerance_seconds"]:
                errs.append(f"voice-over {d:.2f}s ≠ storyboard audio.duration_s {exp}s — run cf_sync.py retime")
            if sb.get("timing_source") == "estimate":
                warns.append("voice-over exists but storyboard timing is still 'estimate' — sync it")
    if sb and man:
        ids = {a["asset_id"] for a in man.get("assets", [])}
        chars = {c["id"] for c in man.get("characters", [])}
        for s in sb["scenes"]:
            for L in s.get("layers", []):
                if L["asset_id"] not in ids:
                    errs.append(f"{s['id']}: layer {L['asset_id']} not in asset manifest (run cf_assets.py sync)")
            for c in s.get("characters", []):
                if c.get("id") and chars and c["id"] not in chars:
                    warns.append(f"{s['id']}: character {c['id']} not in manifest.characters")
    return errs, warns


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?")
    ap.add_argument("--type")
    ap.add_argument("--project")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    results = []
    errs_all, warns_all = [], []
    if args.project:
        root = Path(args.project)
        for rel, typ in KNOWN.items():
            p = root / rel
            if p.exists():
                e = validate_schema(load_json(p), load_schema(typ))
                results.append({"file": rel, "type": typ, "errors": e})
                errs_all += [f"{rel}: {x}" for x in e]
        e, w = cross_checks(root)
        errs_all += e
        warns_all += w
    elif args.file:
        p = Path(args.file)
        typ = args.type or guess_type(p)
        if not typ:
            print("Cannot infer type; pass --type", file=sys.stderr)
            sys.exit(2)
        data = load_json(p)
        e = validate_schema(data, load_schema(typ))
        errs_all += e
        if typ == "storyboard":
            e2, w2 = check_storyboard(data)
            errs_all += e2
            warns_all += w2
        results.append({"file": str(p), "type": typ, "errors": e})
    else:
        ap.error("give FILE or --project")
    if args.json:
        print(json.dumps({"errors": errs_all, "warnings": warns_all, "files": results}, ensure_ascii=False, indent=2))
    else:
        for r in results:
            print(f"[{'ok' if not r['errors'] else 'FAIL'}] {r['file']} ({r['type']})")
        for e in errs_all:
            print(f"[error] {e}")
        for w in warns_all:
            print(f"[warn] {w}")
        print(f"{len(errs_all)} error(s), {len(warns_all)} warning(s)")
    if errs_all:
        sys.exit(2)
    if warns_all and args.strict:
        sys.exit(1)


if __name__ == "__main__":
    main()
