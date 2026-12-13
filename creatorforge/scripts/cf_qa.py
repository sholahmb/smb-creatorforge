#!/usr/bin/env python3
"""Quality Assurance Engine (Stage 17): one report for the whole project.

Runs every automatic check it can and lists the manual checks a human must
confirm. Status per item: PASS, WARN, FAIL, MANUAL (needs human review), SKIP
(not applicable / file missing).

Usage
  cf_qa.py PROJECT_DIR [--out 12_qa/qa_report.md] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import clean_for_speech, config, ffprobe_json, load_json, now_iso, read_text, save_json, which, write_text  # noqa: E402
import cf_audio  # noqa: E402
from cf_duration import estimate  # noqa: E402
from cf_humanize_lint import lint  # noqa: E402
from cf_seo import analyse as seo_analyse  # noqa: E402
from cf_subtitles import check_srt  # noqa: E402
from cf_validate import cross_checks  # noqa: E402
from cf_voice import check_script  # noqa: E402

MANUAL = [
    ("Faktual", "Semua klaim faktual punya sumber di 01_research; angka dan nama sudah dicek ulang."),
    ("Faktual", "Tidak ada kutipan, testimoni, pengalaman pribadi, atau data yang dikarang."),
    ("Naskah", "Narasi sudah dibaca keras-keras: natural, mudah diucapkan, hook ≤3 detik pertama, payoff memuaskan."),
    ("Voice", "Audio didengar penuh: tidak ada salah ucap, tag terbaca, artefak, atau label pembicara yang ikut dibacakan."),
    ("Visual", "Identitas karakter konsisten di semua scene (warna, proporsi, pakaian, ciri khas)."),
    ("Visual", "Tidak ada anggota tubuh terpotong, teks rusak dalam gambar, atau artefak AI yang mengganggu."),
    ("Visual", "Placeholder sudah diganti aset final."),
    ("Sinkronisasi", "Gerak/transisi jatuh pada kata/beat yang tepat; teks layar tidak bertabrakan dengan subtitle."),
    ("Platform", "Elemen penting di dalam safe zone (tidak tertutup UI tombol/caption platform)."),
    ("Hak cipta", "Musik, SFX, font, dan gambar referensi berlisensi untuk penggunaan ini."),
    ("Etika", "Tidak menyesatkan; judul/thumbnail sesuai isi (bukan clickbait palsu)."),
    ("Etika", "Label konten AI/sintetis diaktifkan sesuai aturan platform bila relevan."),
    ("Audiens anak", "Jika untuk anak: tandai 'made for kids' bila wajib, tanpa CTA manipulatif, tanpa konten menakutkan berlebihan."),
]


class Report:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, area: str, check: str, status: str, detail: str = "") -> None:
        self.items.append({"area": area, "check": check, "status": status, "detail": detail})


def qa(root: Path) -> Report:
    r = Report()
    proj = load_json(root / "project.json") if (root / "project.json").exists() else {}
    dec = proj.get("decisions", {})
    lang = proj.get("language", "id")
    target = dec.get("duration_s")

    # Research
    rr = root / "01_research/research_report.md"
    if rr.exists():
        txt = read_text(rr)
        has_src = bool(re.search(r"https?://", txt))
        has_date = bool(re.search(r"20\d\d-\d\d-\d\d|\b20\d\d\b", txt))
        r.add("Riset", "Sumber & tanggal riset tercantum", "PASS" if has_src and has_date else "WARN",
              "" if has_src and has_date else "Tambahkan URL sumber dan tanggal riset.")
        r.add("Riset", "Label data (terverifikasi/estimasi/observasi/editorial)",
              "PASS" if re.search(r"terverifikasi|verified", txt, re.I) else "WARN")
    else:
        r.add("Riset", "Laporan riset", "SKIP", "01_research/research_report.md tidak ada")

    # Script
    sc = root / "03_script/script_clean.md"
    tagged = root / "03_script/script_elevenlabs.txt"
    if sc.exists():
        raw = read_text(sc)
        est = estimate(raw, lang, (dec.get("voice") or {}).get("pace_style", "default") if isinstance(dec.get("voice"), dict) else "default")
        if target:
            diff = est["estimate_seconds"] - target
            st = "PASS" if abs(diff) <= max(3, target * 0.1) else "WARN"
            r.add("Naskah", "Durasi estimasi vs target", st, f"±{est['estimate_seconds']}s vs {target}s ({diff:+.1f}s)")
        rep = lint(raw, lang)
        hi, med = rep["counts"].get("high", 0), rep["counts"].get("medium", 0)
        r.add("Naskah", "Humanizer review", "PASS" if not hi and med <= 2 else ("WARN" if not hi else "FAIL"),
              f"high {hi}, medium {med}, low {rep['counts'].get('low', 0)}")
        if re.search(r"\[[^\]]+\]", raw):
            r.add("Naskah", "Clean script bebas audio tag", "FAIL", "script_clean.md masih berisi [tag]")
        else:
            r.add("Naskah", "Clean script bebas audio tag", "PASS")
    else:
        r.add("Naskah", "Clean script", "SKIP", "03_script/script_clean.md tidak ada")
    if tagged.exists():
        model = (dec.get("voice") or {}).get("model_id", "eleven_v3") if isinstance(dec.get("voice"), dict) else "eleven_v3"
        cr = check_script(read_text(tagged), model)
        errs = [i for i in cr["issues"] if i["level"] == "error"]
        warns = [i for i in cr["issues"] if i["level"] == "warn"]
        r.add("Voice", f"Skrip ElevenLabs valid untuk {model}", "FAIL" if errs else ("WARN" if warns else "PASS"),
              "; ".join(i["message"] for i in (errs + warns)[:3]))
    vd = root / "03_script/voice_direction.md"
    r.add("Voice", "Voice direction notes", "PASS" if vd.exists() else "WARN", "" if vd.exists() else "03_script/voice_direction.md tidak ada")

    # Visual
    for rel, label in (("05_visual/style_bible.md", "Visual Style Bible"), ("05_visual/character_bible.md", "Character Bible")):
        r.add("Visual", label, "PASS" if (root / rel).exists() else "SKIP", "" if (root / rel).exists() else f"{rel} tidak ada")
    man_p = root / "05_visual/asset_manifest.json"
    if man_p.exists():
        man = load_json(man_p)
        assets = man.get("assets", [])
        missing = [a["asset_id"] for a in assets if not (root / a.get("file", "")).exists()]
        placeholders = [a["asset_id"] for a in assets if a.get("status") == "placeholder"]
        no_prompt = [a["asset_id"] for a in assets if a.get("prompt", "TODO") in ("", "TODO")]
        r.add("Visual", "Semua aset punya prompt", "PASS" if not no_prompt else "WARN", ", ".join(no_prompt[:8]))
        r.add("Visual", "File aset tersedia", "PASS" if not missing else "WARN", f"{len(assets) - len(missing)}/{len(assets)}; hilang: {', '.join(missing[:8])}")
        r.add("Visual", "Tidak ada placeholder", "PASS" if not placeholders else "FAIL" if (root / "08_video/final.mp4").exists() else "WARN",
              ", ".join(placeholders[:8]))
    # Storyboard + cross-checks
    sbp = root / "07_storyboard/storyboard.json"
    if sbp.exists():
        errs, warns = cross_checks(root)
        r.add("Storyboard", "Validasi & konsistensi lintas file", "FAIL" if errs else ("WARN" if warns else "PASS"),
              "; ".join((errs + warns)[:4]))
        sb = load_json(sbp)
        r.add("Sinkronisasi", "Timing berbasis audio asli", "PASS" if sb.get("timing_source") in ("alignment", "pauses", "manual") else "WARN",
              f"timing_source = {sb.get('timing_source')}")
    else:
        r.add("Storyboard", "storyboard.json", "SKIP")
    # Audio
    vo = None
    if sbp.exists():
        vo = load_json(sbp).get("audio", {}).get("voiceover")
    if vo and (root / vo).exists() and which("ffmpeg"):
        loud = cf_audio.loudness(str(root / vo))
        li = loud.get("integrated_lufs")
        r.add("Audio", "Loudness voice-over terbaca", "PASS" if li is not None else "WARN", f"{li} LUFS, TP {loud.get('true_peak_db')}")
    else:
        r.add("Audio", "Voice-over final", "SKIP" if not vo else "FAIL", "Belum ada file voice-over" if not vo else f"{vo} tidak ditemukan")
    # Video
    final = root / "08_video/final.mp4"
    if final.exists() and which("ffprobe"):
        pr = ffprobe_json(final)
        v = next((s for s in pr["streams"] if s["codec_type"] == "video"), None)
        a = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
        dur = float(pr["format"]["duration"])
        if v:
            exp_w, exp_h = None, None
            if sbp.exists():
                f = load_json(sbp).get("format", {})
                exp_w, exp_h = f.get("width"), f.get("height")
            res_ok = (exp_w is None) or (v["width"] == exp_w and v["height"] == exp_h)
            r.add("Video", "Resolusi sesuai format", "PASS" if res_ok else "FAIL", f"{v['width']}x{v['height']} (target {exp_w}x{exp_h})")
            r.add("Video", "Codec H.264 + yuv420p", "PASS" if v.get("codec_name") == "h264" and v.get("pix_fmt") == "yuv420p" else "WARN",
                  f"{v.get('codec_name')} {v.get('pix_fmt')}")
        r.add("Video", "Ada audio track", "PASS" if a else "FAIL")
        if sbp.exists():
            sb = load_json(sbp)
            exp = sb["scenes"][-1].get("end") if sb.get("scenes") else None
            if exp:
                r.add("Video", "Durasi video = timeline", "PASS" if abs(dur - exp) <= 0.25 else "FAIL", f"{dur:.2f}s vs {exp:.2f}s")
        if a and which("ffmpeg"):
            loud = cf_audio.loudness(str(final))
            li = loud.get("integrated_lufs")
            tgt = config()["audio"]["target_lufs"]
            r.add("Video", f"Loudness final ≈ {tgt} LUFS", "PASS" if li is not None and abs(li - tgt) <= config()["audio"]["lufs_tolerance"] else "WARN",
                  f"{li} LUFS, TP {loud.get('true_peak_db')} dBTP")
        plats = dec.get("platforms") or []
        pspec = config("platforms")["platforms"]
        for p in plats:
            if p in pspec and dur > pspec[p]["max_duration_s"]:
                r.add("Platform", f"Durasi ≤ batas {pspec[p]['label']}", "FAIL", f"{dur:.0f}s > {pspec[p]['max_duration_s']}s")
    else:
        r.add("Video", "final.mp4", "SKIP", "Belum dirender")
    # Subtitles
    srt = root / "09_subtitles/captions.srt"
    if srt.exists():
        issues = check_srt(str(srt), config()["subtitles"]["social"])
        r.add("Subtitle", "SRT valid & terbaca (CPS, baris, overlap, tanpa tag)", "PASS" if not issues else "WARN", "; ".join(issues[:3]))
    else:
        r.add("Subtitle", "captions.srt", "SKIP")
    # Thumbnail
    th = list((root / "10_thumbnail").glob("*.png")) + list((root / "10_thumbnail").glob("*.jpg")) if (root / "10_thumbnail").exists() else []
    r.add("Thumbnail", "Thumbnail/cover tersedia", "PASS" if th else "SKIP", ", ".join(p.name for p in th[:4]))
    # SEO
    seo_p = root / "11_publishing/seo.json"
    if seo_p.exists():
        iss = seo_analyse(load_json(seo_p))
        e = [i for i in iss if i[0] == "error"]
        w = [i for i in iss if i[0] == "warn"]
        r.add("SEO", "Metadata sesuai batas platform", "FAIL" if e else ("WARN" if w else "PASS"), "; ".join(f"{x[1]}: {x[2]}" for x in (e + w)[:3]))
    else:
        r.add("SEO", "seo.json", "SKIP")
    for area, check in MANUAL:
        r.add(area, check, "MANUAL")
    return r


def to_md(r: Report, root: Path) -> str:
    counts = {s: sum(1 for i in r.items if i["status"] == s) for s in ("PASS", "WARN", "FAIL", "MANUAL", "SKIP")}
    verdict = "BELUM SIAP" if counts["FAIL"] else ("SIAP DENGAN CATATAN" if counts["WARN"] else "SIAP (setelah cek manual)")
    L = [f"# QA report — {root.name}", "", f"Dibuat: {now_iso()}  ", f"**Verdict otomatis: {verdict}**  ",
         f"PASS {counts['PASS']} · WARN {counts['WARN']} · FAIL {counts['FAIL']} · MANUAL {counts['MANUAL']} · SKIP {counts['SKIP']}", "",
         "| Area | Cek | Status | Detail |", "|---|---|---|---|"]
    icon = {"PASS": "✅ PASS", "WARN": "⚠️ WARN", "FAIL": "❌ FAIL", "MANUAL": "👀 MANUAL", "SKIP": "— SKIP"}
    for i in r.items:
        L.append(f"| {i['area']} | {i['check']} | {icon[i['status']]} | {i['detail'].replace('|', '/')} |")
    L += ["", "Item MANUAL wajib dikonfirmasi manusia sebelum publikasi. Verdict otomatis tidak menggantikan review."]
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    root = Path(args.project).resolve()
    rep = qa(root)
    md = to_md(rep, root)
    out = Path(args.out) if args.out else root / "12_qa/qa_report.md"
    write_text(out, md)
    save_json(out.with_suffix(".json"), rep.items)
    if args.json:
        print(json.dumps(rep.items, ensure_ascii=False, indent=2))
    else:
        print(md)
    sys.exit(2 if any(i["status"] == "FAIL" for i in rep.items) else 0)


if __name__ == "__main__":
    main()
