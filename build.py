#!/usr/bin/env python3
"""Validate, test and package the CreatorForge skill.

Steps
  1. Structure & frontmatter validation (Agent Skills rules: one SKILL.md,
     allowed frontmatter keys, kebab-case name ≤64, description ≤1024 chars
     without angle brackets, compatibility ≤500, body <500 lines).
  2. Every path mentioned in SKILL.md / references (references/*.md,
     templates/*, scripts/cf_*.py, schemas, config) exists.
  3. JSON files parse; JSON templates validate against their schemas.
  4. Unit tests (tests/test_scripts.py); optional e2e (--e2e, needs FFmpeg + Pillow).
  5. Package → dist/creatorforge.skill and dist/creatorforge.zip (identical
     content; top-level folder "creatorforge/"; evals/ and caches excluded)
     + dist/SHA256SUMS.txt.

Usage: python3 build.py [--skip-tests] [--e2e] [--out dist]
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "creatorforge"
ALLOWED_KEYS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
EXCLUDE_DIRS = {"__pycache__", "node_modules", ".pytest_cache"}
EXCLUDE_GLOBS = {"*.pyc", "*.bak", ".DS_Store"}
ROOT_EXCLUDE = {"evals"}


def frontmatter(text: str) -> tuple[dict, str]:
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        raise SystemExit("✗ SKILL.md: no YAML frontmatter")
    try:
        import yaml  # type: ignore
        fm = yaml.safe_load(m.group(1))
    except ImportError:  # minimal fallback: top-level "key: value" pairs
        fm = {}
        for line in m.group(1).splitlines():
            if line and not line.startswith((" ", "\t")) and ":" in line:
                k, v = line.split(":", 1)
                fm[k.strip()] = v.strip().strip("'\"") or {}
    if not isinstance(fm, dict):
        raise SystemExit("✗ frontmatter is not a mapping")
    return fm, m.group(2)


def validate() -> list[str]:
    errs: list[str] = []
    skill_md = SKILL / "SKILL.md"
    mds = [p for p in SKILL.rglob("SKILL.md") if not set(p.relative_to(SKILL).parts[:-1]) & (EXCLUDE_DIRS | ROOT_EXCLUDE)]
    if mds != [skill_md]:
        errs.append(f"exactly one SKILL.md expected, found {[str(p) for p in mds]}")
    fm, body = frontmatter(skill_md.read_text(encoding="utf-8"))
    extra = set(fm) - ALLOWED_KEYS
    if extra:
        errs.append(f"unexpected frontmatter keys: {sorted(extra)}")
    name = str(fm.get("name", ""))
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        errs.append(f"invalid name '{name}'")
    if name != SKILL.name:
        errs.append(f"name '{name}' ≠ folder '{SKILL.name}'")
    desc = str(fm.get("description", ""))
    if not desc or len(desc) > 1024 or "<" in desc or ">" in desc:
        errs.append(f"description must be 1-1024 chars without < > (is {len(desc)})")
    if len(str(fm.get("compatibility", ""))) > 500:
        errs.append("compatibility > 500 chars")
    n_lines = body.count("\n") + 1
    if n_lines >= 500:
        errs.append(f"SKILL.md body has {n_lines} lines (keep < 500)")
    # referenced paths
    texts = {skill_md: skill_md.read_text(encoding="utf-8")}
    texts.update({p: p.read_text(encoding="utf-8") for p in (SKILL / "references").glob("*.md")})
    pat = re.compile(r"(?<![\w/.-])((?:references|templates|schemas|config|scripts|examples)/[\w./-]+\w)")
    for path, text in texts.items():
        for ref in sorted(set(pat.findall(text))):
            if "<" in ref or "*" in ref:
                continue
            target = SKILL / ref
            if not target.exists():
                errs.append(f"{path.relative_to(ROOT)} mentions missing path: {ref}")
    for ref in sorted(set(re.findall(r"\b(cf_[a-z_]+\.py)\b", "\n".join(texts.values())))):
        if not (SKILL / "scripts" / ref).exists():
            errs.append(f"mentioned script does not exist: {ref}")
    # json
    for p in SKILL.rglob("*.json"):
        if set(p.relative_to(SKILL).parts) & EXCLUDE_DIRS:
            continue
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errs.append(f"{p.relative_to(ROOT)}: invalid JSON ({e})")
    for tpl, typ in (("concepts.template.json", "concepts"), ("asset_manifest.template.json", "asset_manifest"),
                     ("seo.template.json", "seo")):
        r = subprocess.run([sys.executable, str(SKILL / "scripts/cf_validate.py"), str(SKILL / "templates" / tpl), "--type", typ],
                           capture_output=True, text=True)
        if r.returncode != 0:
            errs.append(f"template {tpl} invalid: {r.stdout.strip()[-300:]}")
    # scripts executable + --help works
    for p in sorted((SKILL / "scripts").glob("cf_*.py")):
        if p.name == "cf_common.py":
            continue
        r = subprocess.run([sys.executable, str(p), "--help"], capture_output=True, text=True)
        if r.returncode != 0:
            errs.append(f"{p.name} --help failed: {r.stderr.strip()[-200:]}")
    return errs


def excluded(rel: Path) -> bool:
    parts = rel.parts
    if set(parts) & EXCLUDE_DIRS:
        return True
    if len(parts) > 1 and parts[1] in ROOT_EXCLUDE:
        return True
    return any(fnmatch.fnmatch(rel.name, g) for g in EXCLUDE_GLOBS)


def package(out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in SKILL.rglob("*") if p.is_file() and not excluded(p.relative_to(ROOT)))
    made = []
    for name in ("creatorforge.skill", "creatorforge.zip"):
        target = out / name
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
            for f in files:
                info = zipfile.ZipInfo(str(f.relative_to(ROOT)), date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (0o755 if f.suffix == ".py" else 0o644) << 16
                z.writestr(info, f.read_bytes())
        made.append(target)
    sums = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in made]
    (out / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n")
    print(f"✓ packaged {len(files)} files → " + ", ".join(str(p.relative_to(ROOT)) for p in made))
    for s in sums:
        print("  " + s)
    return made


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-tests", action="store_true")
    ap.add_argument("--e2e", action="store_true")
    ap.add_argument("--out", default="dist")
    a = ap.parse_args()
    errs = validate()
    if errs:
        print("✗ validation failed:")
        for e in errs:
            print("  - " + e)
        sys.exit(1)
    print("✓ skill structure, frontmatter, paths, JSON, templates and script --help OK")
    if not a.skip_tests:
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=ROOT)
        if r.returncode != 0:
            sys.exit(1)
        print("✓ unit tests passed")
    if a.e2e:
        r = subprocess.run([sys.executable, "tests/run_e2e.py"], cwd=ROOT)
        if r.returncode not in (0, 77):
            sys.exit(1)
        print("✓ e2e passed" if r.returncode == 0 else "· e2e skipped (FFmpeg/Pillow missing)")
    package(ROOT / a.out)


if __name__ == "__main__":
    main()
