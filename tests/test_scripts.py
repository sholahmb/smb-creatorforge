#!/usr/bin/env python3
"""Unit tests for the CreatorForge scripts (stdlib unittest; Pillow/FFmpeg tests skip when missing).

Run:  python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "creatorforge"
SCRIPTS = SKILL / "scripts"
EXAMPLE = SKILL / "examples" / "kancil-buaya"
sys.path.insert(0, str(SCRIPTS))

import cf_common as C  # noqa: E402
from cf_duration import estimate  # noqa: E402
from cf_humanize_lint import lint  # noqa: E402
from cf_score import score  # noqa: E402
from cf_seo import analyse  # noqa: E402
from cf_subtitles import group_cues, to_srt  # noqa: E402
from cf_sync import from_char_alignment, map_tokens  # noqa: E402
from cf_voice import check_script, chunk_text  # noqa: E402

HAS_PIL = C.pillow_available()
HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))

DIALOGUE = """SPEAKER: NARATOR
[curious] Kancil itu kecil. Tapi sungainya penuh buaya.

SPEAKER: KANCIL
[mischievously] Buaya! Raja hutan bagi-bagi daging!

BUAYA: [surprised] Lho? Dagingnya mana?
"""


def run_script(name: str, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPTS / name), *args], capture_output=True, text=True, cwd=cwd)


class TestCommon(unittest.TestCase):
    def test_strip_tags_keeps_numbers_in_brackets(self):
        self.assertEqual(C.strip_audio_tags("[excited] Halo [1] dunia").split(), ["Halo", "[1]", "dunia"])

    def test_speaker_blocks_and_inline_labels(self):
        blocks = C.parse_speaker_blocks(DIALOGUE)
        self.assertEqual([b["speaker"] for b in blocks], ["NARATOR", "KANCIL", "BUAYA"])
        self.assertNotIn("BUAYA:", blocks[2]["text"])

    def test_clean_for_speech_removes_labels_tags_and_breaks(self):
        clean = C.clean_for_speech(DIALOGUE + '\nNARATOR: Selesai. <break time="1s" />')
        for bad in ("SPEAKER", "[", "<break", "NARATOR:"):
            self.assertNotIn(bad, clean)
        self.assertIn("Dagingnya mana?", clean)

    def test_resolve_format(self):
        self.assertEqual(C.resolve_format("9:16"), (1080, 1920))
        self.assertEqual(C.resolve_format("16:9"), (1920, 1080))

    def test_fmt_ts(self):
        self.assertEqual(C.fmt_ts(3661.5), "01:01:01,500")

    def test_schema_validator(self):
        schema = C.load_schema("storyboard")
        bad = {"schema_version": "1", "format": {"aspect_ratio": "9:16"}, "scenes": [{"id": "X1", "narration": "a"}]}
        errs = C.validate_schema(bad, schema)
        self.assertTrue(any("pattern" in e or "X1" in e for e in errs), errs)
        good = {"schema_version": "1", "format": {"aspect_ratio": "9:16"}, "scenes": [{"id": "S01", "narration": "a"}]}
        self.assertEqual(C.validate_schema(good, schema), [])

    def test_all_json_config_and_schemas_parse(self):
        for p in list((SKILL / "config").glob("*.json")) + list((SKILL / "schemas").glob("*.json")):
            json.loads(p.read_text(encoding="utf-8"))


class TestScriptTools(unittest.TestCase):
    def test_duration_estimate_scales_with_words(self):
        short = estimate("Satu dua tiga empat lima.", "id", "default")
        long = estimate(" ".join(["kata"] * 140) + ".", "id", "default")
        self.assertLess(short["estimate_seconds"], long["estimate_seconds"])
        self.assertAlmostEqual(long["speech_seconds"], 60.0, delta=1.0)  # 140 words at 140 wpm

    def test_duration_ignores_tags(self):
        a = estimate("Halo semua.", "id", "default")
        b = estimate("[excited] Halo semua.", "id", "default")
        self.assertEqual(a["words"], b["words"])

    def test_voice_check_v3_ok_and_v2_flags_tags(self):
        v3 = check_script(DIALOGUE, "eleven_v3")
        self.assertFalse([i for i in v3["issues"] if i["level"] == "error"], v3["issues"])
        self.assertEqual(sorted(v3["speakers"]), ["BUAYA", "KANCIL", "NARATOR"])
        v2 = check_script(DIALOGUE, "eleven_multilingual_v2")
        self.assertTrue([i for i in v2["issues"] if i["level"] == "error"], "tags must be an error for v2")

    def test_chunk_respects_limit(self):
        text = "\n\n".join(["Kalimat pendek nomor %d yang cukup panjang untuk diuji." % i for i in range(60)])
        chunks = chunk_text(text, 400)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(c) <= 400 for c in chunks))
        self.assertEqual("".join(chunks).replace("\n", "").replace(" ", ""), text.replace("\n", "").replace(" ", ""))

    def test_humanizer_flags_cliche_not_clean_text(self):
        rep = lint("Tahukah kamu bahwa madu merupakan makanan yang tidak dapat basi? Mari kita telusuri.", "id")
        self.assertTrue(any(f["type"] == "cliche" for f in rep["findings"]))
        self.assertIn("Bukan detektor AI", rep["disclaimer"])
        clean = lint((EXAMPLE / "03_script/script_clean.md").read_text(encoding="utf-8"), "id")
        self.assertEqual(clean["counts"].get("high", 0), 0)

    def test_score_weights(self):
        weights = C.config()["scoring"]["weights"]
        self.assertAlmostEqual(sum(weights.values()), 1.0, places=6)
        c = {"scores": {k: 10 for k in weights}}
        self.assertEqual(score(c, weights), 100.0)


class TestSyncAndSubtitles(unittest.TestCase):
    def test_char_alignment_skips_tags(self):
        text = "[curious] Halo dunia."
        al = {"characters": list(text), "character_start_times_seconds": [i * 0.1 for i in range(len(text))],
              "character_end_times_seconds": [i * 0.1 + 0.1 for i in range(len(text))]}
        ws = from_char_alignment(al)
        self.assertEqual([w["text"] for w in ws], ["Halo", "dunia."])
        self.assertAlmostEqual(ws[0]["start"], 1.0, places=3)

    def test_map_tokens_tolerates_small_differences(self):
        m = map_tokens(["kancil", "itu", "kecil", "tapi"], ["kancil", "itu", "kecil", "tapi"])
        self.assertEqual(m, {0: 0, 1: 1, 2: 2, 3: 3})

    def test_group_cues_social(self):
        rules = C.config()["subtitles"]["social"]
        ws = [{"text": t, "start": i * 0.3, "end": i * 0.3 + 0.25} for i, t in
              enumerate("Kancil itu kecil. Tapi coba lihat sungainya, penuh buaya lapar yang menunggu di sana.".split())]
        cues = group_cues(ws, rules)
        self.assertTrue(all(len(c["words"]) <= rules["max_words"] for c in cues))
        for a, b in zip(cues, cues[1:]):
            self.assertLessEqual(a["end"], b["start"])
        srt = to_srt(cues, rules, False)
        self.assertTrue(srt.startswith("1\n00:00:00,000 --> "))


class TestSeoAndValidation(unittest.TestCase):
    def test_example_seo_has_no_errors(self):
        seo = json.loads((EXAMPLE / "11_publishing/seo.json").read_text(encoding="utf-8"))
        self.assertFalse([i for i in analyse(seo) if i[0] == "error"])

    def test_seo_catches_long_title_and_bad_hashtag(self):
        seo = {"primary_keyword": "kancil", "platforms": {"youtube_shorts": {
            "titles": ["x" * 120], "description": "kancil", "hashtags": ["#bad tag"]}}}
        errs = [i for i in analyse(seo) if i[0] == "error"]
        self.assertGreaterEqual(len(errs), 2, errs)

    def test_validate_example_project(self):
        r = run_script("cf_validate.py", "--project", str(EXAMPLE))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_templates_validate(self):
        for name, typ in (("concepts.template.json", "concepts"), ("asset_manifest.template.json", "asset_manifest"),
                          ("seo.template.json", "seo")):
            r = run_script("cf_validate.py", str(SKILL / "templates" / name), "--type", typ)
            self.assertEqual(r.returncode, 0, name + r.stdout + r.stderr)

    def test_project_init_and_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run_script("cf_project.py", "init", "--title", "Uji Coba", "--root", tmp, "--mode", "quick")
            self.assertEqual(r.returncode, 0, r.stderr)
            proj = Path(tmp) / "uji-coba"
            self.assertTrue((proj / "project.json").exists())
            run_script("cf_project.py", "set", str(proj), "decisions.duration_s=45")
            r = run_script("cf_project.py", "get", str(proj), "decisions.duration_s")
            self.assertIn("45", r.stdout)


@unittest.skipUnless(HAS_PIL, "Pillow not installed")
class TestImages(unittest.TestCase):
    def test_cutout_flood_keeps_interior_white(self):
        from PIL import Image, ImageDraw
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "white.png"
            im = Image.new("RGB", (300, 400), (250, 250, 250))
            d = ImageDraw.Draw(im)
            d.ellipse([60, 40, 240, 220], fill=(180, 110, 60))
            d.ellipse([110, 100, 140, 130], fill=(252, 252, 252))  # white eye inside the subject
            im.save(src)
            out = Path(tmp) / "out.png"
            r = run_script("cf_assets.py", "cutout", str(src), "--out", str(out))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with Image.open(out) as res:
                self.assertEqual(res.getpixel((2, 2))[3], 0)
                self.assertEqual(res.getpixel((125, 115))[3], 255)

    def test_placeholders_and_thumbnail(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "p"
            shutil.copytree(EXAMPLE, proj)
            man = proj / "05_visual/asset_manifest.json"
            r = run_script("cf_assets.py", "placeholders", str(man), "--root", str(proj))
            self.assertEqual(r.returncode, 0, r.stderr)
            bg = proj / "06_assets/backgrounds/BG_RIVERBANK_001.png"
            ch = proj / "06_assets/characters/CHAR_KANCIL_005_LAUGHING.png"
            self.assertTrue(bg.exists() and ch.exists())
            r = run_script("cf_thumbnail.py", "make", "--bg", str(bg), "--cutout", str(ch), "--text", "Buaya *DITIPU*?",
                           "--preset", "youtube", "--variants", "2", "--outdir", str(proj / "10_thumbnail"))
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            thumbs = sorted((proj / "10_thumbnail").glob("*.png"))
            self.assertGreaterEqual(len(thumbs), 2)
            from PIL import Image
            with Image.open(thumbs[0]) as im:
                self.assertEqual(im.size, (1280, 720))


@unittest.skipUnless(HAS_FFMPEG, "FFmpeg not installed")
class TestRenderCheck(unittest.TestCase):
    def test_render_check_reports_ffmpeg(self):
        r = run_script("cf_render.py", "check")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(json.loads(r.stdout[r.stdout.index("{"): r.stdout.rindex("}") + 1])["ffmpeg"])


if __name__ == "__main__":
    unittest.main()
