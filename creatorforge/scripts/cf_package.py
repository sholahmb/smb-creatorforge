#!/usr/bin/env python3
"""Bundle a project's deliverables into one ready-to-publish ZIP (Stage 18).

The package mirrors the project folders, adds MANIFEST.md (file list, sizes,
SHA-256) and README.md (how to use the package), and skips temp/backup files.
Large intermediate renders are excluded unless --include-intermediates.

Usage
  cf_package.py PROJECT_DIR [--out deliverables/<slug>_package.zip] [--include-intermediates] [--no-assets]
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import load_json, md_table, now_iso, ok, warn  # noqa: E402

EXCLUDE_SUFFIX = {".tmp", ".bak", ".pyc", ".log"}
EXCLUDE_DIRS = {"deliverables", "__pycache__", ".git", "render_tmp"}
INTERMEDIATE = {"08_video/preview.mp4", "08_video/animatic.mp4"}

README = """# {title} — paket konten CreatorForge

Isi paket:
- 01_research — laporan riset, sumber, sinyal keyword
- 02_concepts — rekomendasi konsep & skor editorial
- 03_script — Clean Script, ElevenLabs Ready Script, Voice Direction Notes
- 04_audio — voice-over, alignment/word timings, analisis audio, musik/SFX
- 05_visual — Visual Style Bible, Character Bible, asset manifest, prompt gambar
- 06_assets — aset visual (karakter, background, props, FX)
- 07_storyboard — storyboard.json/.md, shot list
- 08_video — video final (dan still/contact sheet)
- 09_subtitles — SRT / VTT / ASS
- 10_thumbnail — thumbnail / cover
- 11_publishing — publishing kit (judul, deskripsi, caption, hashtag)
- 12_qa — laporan QA

Mulai dari 11_publishing/publishing_kit.md dan 12_qa/qa_report.md.
"""


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--out")
    ap.add_argument("--include-intermediates", action="store_true")
    ap.add_argument("--no-assets", action="store_true", help="skip 06_assets (smaller package)")
    args = ap.parse_args()
    root = Path(args.project).resolve()
    proj = load_json(root / "project.json") if (root / "project.json").exists() else {"project": {"slug": root.name, "title": root.name}}
    slug = proj["project"]["slug"]
    out = Path(args.out) if args.out else root / "deliverables" / f"{slug}_package.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    files = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in EXCLUDE_DIRS for part in rel.parts) or p.suffix in EXCLUDE_SUFFIX or p.name.endswith(".json.bak"):
            continue
        if args.no_assets and rel.parts[0] == "06_assets":
            continue
        if not args.include_intermediates and str(rel) in INTERMEDIATE:
            continue
        files.append((p, rel))
    if not (root / "08_video/final.mp4").exists():
        warn("08_video/final.mp4 not found — packaging pre-production materials only.")
    rows = [[str(rel), f"{p.stat().st_size / 1024:.1f} KB", sha256(p)[:16]] for p, rel in files]
    manifest = f"# Manifest — {slug}\n\nDibuat {now_iso()} · {len(files)} file\n\n" + md_table(["File", "Ukuran", "SHA-256 (16)"], rows) + "\n"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{slug}/README.md", README.format(title=proj["project"].get("title", slug)))
        z.writestr(f"{slug}/MANIFEST.md", manifest)
        for p, rel in files:
            z.write(p, f"{slug}/{rel}")
    ok(f"Package → {out} ({len(files)} files, {out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
