#!/usr/bin/env python3
"""End-to-end pipeline test on the Kancil & Buaya example (no paid APIs, no network).

Copies the example project to a work folder, generates synthetic media
(tests/make_test_media.py), then runs Stage 12-18 tooling:
audio analysis → word timing → retime → placeholders → subtitles → render
(preview animatic) → stills → thumbnail → SEO → validate → QA → package,
and asserts the key outputs.

Usage: python3 tests/run_e2e.py [--workdir DIR] [--full] [--keep]
Exit 0 = pass, 1 = failure, 77 = skipped (FFmpeg or Pillow missing).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "creatorforge" / "scripts"
EXAMPLE = ROOT / "creatorforge" / "examples" / "kancil-buaya"
sys.path.insert(0, str(SCRIPTS))
from cf_common import media_duration, pillow_available  # noqa: E402


def step(name: str, cmd: list[str], cwd: Path, ok_codes: tuple[int, ...] = (0,)) -> str:
    t = time.time()
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    dt = time.time() - t
    if r.returncode not in ok_codes:
        print(f"✗ {name} ({dt:.1f}s)\n$ {' '.join(cmd)}\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}")
        sys.exit(1)
    print(f"✓ {name} ({dt:.1f}s)")
    return r.stdout


def py(script: str, *args: str) -> list[str]:
    return [sys.executable, str(SCRIPTS / script), *args]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workdir")
    ap.add_argument("--full", action="store_true", help="full-resolution render instead of --preview")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")) or not pillow_available():
        print("SKIP: FFmpeg/ffprobe and Pillow are required for the e2e test.")
        sys.exit(77)
    base = Path(a.workdir).resolve() if a.workdir else Path(tempfile.mkdtemp(prefix="cf_e2e_"))
    P = base / "kancil-buaya"
    if P.exists():
        shutil.rmtree(P)
    shutil.copytree(EXAMPLE, P)
    print(f"Project copy: {P}")

    step("synthetic media", [sys.executable, str(ROOT / "tests" / "make_test_media.py"), str(P)], P)
    step("audio analyze", py("cf_audio.py", "analyze", "04_audio/voiceover.wav", "--out", "04_audio/audio_analysis.json"), P)
    step("alignment → words", py("cf_sync.py", "words", "04_audio/voiceover.alignment.json", "--out", "04_audio/words.json"), P)
    step("retime storyboard", py("cf_sync.py", "retime", "07_storyboard/storyboard.json", "--words", "04_audio/words.json",
                                 "--audio", "04_audio/voiceover.wav"), P)
    step("asset sync", py("cf_assets.py", "sync", "05_visual/asset_manifest.json", "07_storyboard/storyboard.json"), P)
    step("placeholders", py("cf_assets.py", "placeholders", "05_visual/asset_manifest.json", "--root", "."), P)
    step("asset check", py("cf_assets.py", "check", "05_visual/asset_manifest.json", "--root", "."), P)
    step("prompts export", py("cf_assets.py", "prompts", "05_visual/asset_manifest.json", "--generator", "midjourney",
                              "--outdir", "05_visual/prompts"), P)
    step("subtitles", py("cf_subtitles.py", "--words", "04_audio/words.json", "--preset", "social", "--outdir", "09_subtitles",
                         "--ass", "--highlight", "--width", "1080", "--height", "1920"), P)
    step("subtitle check", py("cf_subtitles.py", "check", "09_subtitles/captions.srt", "--preset", "social"), P)
    out_video = "08_video/final.mp4" if a.full else "08_video/animatic.mp4"
    render = py("cf_render.py", "render", ".", "--subtitles", "09_subtitles/captions.ass", "--out", out_video)
    if not a.full:
        render.append("--preview")
    step("render", render, P)
    step("stills", py("cf_render.py", "stills", ".", "--video", out_video), P)
    step("thumbnail", py("cf_thumbnail.py", "make", "--bg", "06_assets/backgrounds/BG_RIVER_SIDE_001.png", "--cutout",
                         "06_assets/characters/CHAR_KANCIL_005_LAUGHING.png", "--text", "Buaya *DITIPU* Kancil?",
                         "--preset", "youtube", "--variants", "2", "--outdir", "10_thumbnail"), P)
    step("seo kit", py("cf_seo.py", "11_publishing/seo.json", "--out", "11_publishing/publishing_kit.md"), P)
    step("validate project", py("cf_validate.py", "--project", "."), P)
    qa_out = step("qa (exit 2 allowed: FAIL items are reported, not a crash)", py("cf_qa.py", ".", "--json"), P, ok_codes=(0, 2))
    step("package", py("cf_package.py", ".", "--out", "deliverables/kancil-buaya_package.zip"), P)

    # ---- assertions
    sb = json.loads((P / "07_storyboard/storyboard.json").read_text(encoding="utf-8"))
    vo = media_duration(P / "04_audio/voiceover.wav")
    vid = media_duration(P / out_video)
    end = max(s["end"] for s in sb["scenes"])
    checks = {
        "timing from alignment": sb.get("timing_source") == "alignment",
        "scenes contiguous": all(abs(x["end"] - y["start"]) < 1e-3 for x, y in zip(sb["scenes"], sb["scenes"][1:])),
        "video ≈ voice-over + tail": abs(vid - (vo + float(sb["audio"].get("tail_s", 0.6)))) < 0.6,
        "video ≈ storyboard end": abs(vid - end) < 0.3,
        "words.json non-empty": len(json.loads((P / "04_audio/words.json").read_text())["words"]) > 50,
        "captions.ass exists": (P / "09_subtitles/captions.ass").exists(),
        "contact sheet exists": (P / "08_video/stills/contact_sheet.jpg").exists(),
        "thumbnails ≥2": len(list((P / "10_thumbnail").glob("*.png"))) >= 2,
        "qa report exists": (P / "12_qa/qa_report.md").exists(),
        "package exists": (P / "deliverables/kancil-buaya_package.zip").exists(),
    }
    try:
        qa = json.loads(qa_out[qa_out.index("["): qa_out.rindex("]") + 1])
        statuses = [i["status"] for i in qa]
        checks["qa flags placeholders (not 'ready')"] = any(
            i["check"].startswith("Tidak ada placeholder") and i["status"] in ("WARN", "FAIL") for i in qa)
        print("QA:", {s: statuses.count(s) for s in sorted(set(statuses))})
    except ValueError:
        checks["qa json parsed"] = False
    print(f"Voice-over {vo:.2f}s · video {vid:.2f}s · storyboard end {end:.2f}s")
    failed = [k for k, v in checks.items() if not v]
    for k, v in checks.items():
        print(f"  {'✓' if v else '✗'} {k}")
    if not a.keep and not a.workdir and not failed:
        shutil.rmtree(base, ignore_errors=True)
    else:
        print(f"Output kept at {P}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
