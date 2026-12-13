#!/usr/bin/env python3
"""Audio analysis for audio-driven production (Stage 12). Requires FFmpeg.

Subcommands
  analyze   Duration, sample rate, loudness (EBU R128 integrated LUFS, true peak,
            LRA), leading/trailing silence and pause map (silencedetect).
            Optional --beats estimates music tempo and beat times (for cutting
            on the beat). Output: audio_analysis.json
  normalize Loudness-normalise a voice-over (two-pass loudnorm) to the target
            (default -14 LUFS / -1.5 dBTP) and optionally trim long silences
            at the start and end.
  probe     Print basic stream info.

Usage
  cf_audio.py analyze 04_audio/voiceover.mp3 --out 04_audio/audio_analysis.json
  cf_audio.py analyze 04_audio/music/track.mp3 --beats --out 04_audio/music_analysis.json
  cf_audio.py normalize 04_audio/voiceover_raw.wav --out 04_audio/voiceover.wav --trim
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from array import array
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import config, fail, ffprobe_json, ok, run, save_json, warn, which  # noqa: E402


def need_ffmpeg() -> None:
    if not which("ffmpeg"):
        fail("FFmpeg is required for audio analysis. Install it (e.g. apt install ffmpeg / brew install ffmpeg).")


def silences(path: str, noise_db: float, min_s: float) -> list[dict]:
    res = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
                          f"silencedetect=noise={noise_db}dB:d={min_s}", "-f", "null", "-"],
                         capture_output=True, text=True)
    out: list[dict] = []
    start = None
    for line in res.stderr.splitlines():
        m = re.search(r"silence_start:\s*([-0-9.]+)", line)
        if m:
            start = max(0.0, float(m.group(1)))
            continue
        m = re.search(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)", line)
        if m and start is not None:
            out.append({"start": round(start, 3), "end": round(float(m.group(1)), 3), "duration": round(float(m.group(2)), 3)})
            start = None
    if start is not None:
        out.append({"start": round(start, 3), "end": None, "duration": None})
    return out


def loudness(path: str) -> dict:
    res = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
                          "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.S)
    if not m:
        return {}
    d = json.loads(m.group(0))
    def f(k):
        try:
            return round(float(d[k]), 2)
        except (KeyError, ValueError):
            return None
    return {"integrated_lufs": f("input_i"), "true_peak_db": f("input_tp"), "lra": f("input_lra"),
            "threshold": f("input_thresh"), "_loudnorm_measure": d}


def pcm_envelope(path: str, rate: int = 8000, hop: float = 0.01) -> tuple[list[float], float]:
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(rate),
                           "-f", "s16le", "-"], capture_output=True)
    samples = array("h")
    samples.frombytes(proc.stdout[: len(proc.stdout) // 2 * 2])
    n = int(rate * hop)
    env = []
    for i in range(0, len(samples) - n, n):
        chunk = samples[i:i + n]
        env.append(math.sqrt(sum(s * s for s in chunk) / n) / 32768.0)
    return env, hop


def estimate_beats(path: str) -> dict:
    env, hop = pcm_envelope(path)
    if len(env) < 400:
        return {"bpm": None, "beats": [], "note": "audio too short for tempo estimate"}
    # onset strength: positive first difference of log energy
    loge = [math.log(1e-6 + e) for e in env]
    onset = [max(0.0, loge[i] - loge[i - 1]) for i in range(1, len(loge))]
    mean = sum(onset) / len(onset)
    onset = [o - mean for o in onset]
    fps = 1 / hop
    best_lag, best_val = None, -1e18
    lag_min, lag_max = int(fps * 60 / 180), int(fps * 60 / 70)
    for lag in range(lag_min, lag_max + 1):
        val = sum(onset[i] * onset[i - lag] for i in range(lag, len(onset)))
        # mild preference for 90-130 bpm
        bpm = 60 * fps / lag
        val *= 1.0 + 0.1 * math.exp(-((bpm - 110) / 40) ** 2)
        if val > best_val:
            best_val, best_lag = val, lag
    bpm = 60 * fps / best_lag
    # phase: choose offset maximizing onset sum on the grid
    best_off, best_sum = 0, -1e18
    for off in range(best_lag):
        s = sum(onset[i] for i in range(off, len(onset), best_lag))
        if s > best_sum:
            best_sum, best_off = s, off
    beats = [round((i + 1) * hop, 3) for i in range(best_off, len(onset), best_lag)]
    return {"bpm": round(bpm, 1), "beats": beats, "downbeats_every": 4,
            "note": "Estimasi tempo sederhana (autokorelasi onset). Verifikasi dengan telinga sebelum memotong tepat di beat."}


def cmd_analyze(args) -> None:
    need_ffmpeg()
    cfg = config()["audio"]
    probe = ffprobe_json(args.audio)
    a_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "audio"]
    if not a_streams:
        fail("No audio stream found.")
    st = a_streams[0]
    duration = float(probe["format"].get("duration") or st.get("duration") or 0)
    sil = silences(args.audio, args.noise_db if args.noise_db is not None else cfg["silence_noise_db"],
                   args.min_silence if args.min_silence is not None else cfg["silence_min_seconds"])
    for s in sil:
        if s["end"] is None:
            s["end"] = round(duration, 3)
            s["duration"] = round(duration - s["start"], 3)
    leading = sil[0]["end"] if sil and sil[0]["start"] <= 0.01 else 0.0
    trailing = round(duration - sil[-1]["start"], 3) if sil and sil[-1]["end"] >= duration - 0.02 else 0.0
    pauses = [s for s in sil if s["start"] > 0.01 and s["end"] < duration - 0.02]
    speech_segments = []
    cursor = leading
    for p in pauses:
        speech_segments.append({"start": round(cursor, 3), "end": p["start"]})
        cursor = p["end"]
    speech_segments.append({"start": round(cursor, 3), "end": round(duration - trailing, 3)})
    loud = loudness(args.audio)
    result = {
        "file": str(args.audio), "duration_s": round(duration, 3), "codec": st.get("codec_name"),
        "sample_rate": int(st.get("sample_rate", 0) or 0), "channels": st.get("channels"),
        "loudness": {k: v for k, v in loud.items() if not k.startswith("_")},
        "leading_silence_s": round(leading, 3), "trailing_silence_s": round(trailing, 3),
        "pauses": pauses, "speech_segments": speech_segments,
        "speech_duration_s": round(duration - leading - trailing, 3),
        "recommendations": [],
    }
    recs = result["recommendations"]
    if leading > cfg["max_leading_silence"]:
        recs.append(f"Leading silence {leading:.2f}s: trim to ≤{cfg['max_leading_silence']}s so the hook starts immediately (cf_audio.py normalize --trim).")
    if trailing > cfg["max_trailing_silence"]:
        recs.append(f"Trailing silence {trailing:.2f}s: trim or use it for the ending card.")
    li = result["loudness"].get("integrated_lufs")
    if li is not None and abs(li - cfg["target_lufs"]) > cfg["lufs_tolerance"] and li > -70:
        recs.append(f"Integrated loudness {li} LUFS (target {cfg['target_lufs']}). Final mix is normalised during render; or run cf_audio.py normalize.")
    tp = result["loudness"].get("true_peak_db")
    if tp is not None and tp > -1.0:
        recs.append(f"True peak {tp} dBTP is hot; risk of clipping after platform encoding.")
    long_pauses = [p for p in pauses if p["duration"] > 1.2]
    if long_pauses:
        recs.append(f"{len(long_pauses)} pause(s) longer than 1.2s — check they are intentional (dramatic beat) or tighten.")
    if args.beats:
        result["beats"] = estimate_beats(args.audio)
    if args.out:
        save_json(args.out, result)
        ok(f"Saved {args.out}")
    summary = {k: result[k] for k in ("duration_s", "speech_duration_s", "leading_silence_s", "trailing_silence_s", "loudness")}
    summary["pauses"] = len(pauses)
    if args.beats:
        summary["bpm"] = result["beats"]["bpm"]
    print(json.dumps(summary, indent=2))
    for r in recs:
        warn(r)


def cmd_normalize(args) -> None:
    need_ffmpeg()
    cfg = config()["audio"]
    meas = loudness(args.audio).get("_loudnorm_measure")
    filters = []
    if args.trim:
        filters.append(f"silenceremove=start_periods=1:start_silence=0.15:start_threshold={cfg['silence_noise_db']}dB")
        filters.append("areverse")
        filters.append(f"silenceremove=start_periods=1:start_silence=0.4:start_threshold={cfg['silence_noise_db']}dB")
        filters.append("areverse")
    ln = f"loudnorm=I={args.lufs}:TP={args.tp}:LRA={cfg['target_lra']}"
    if meas:
        ln += (f":measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:measured_LRA={meas['input_lra']}"
               f":measured_thresh={meas['input_thresh']}:offset={meas['target_offset']}:linear=true")
    filters.append(ln)
    out = Path(args.out)
    codec = ["-c:a", "pcm_s24le"] if out.suffix.lower() == ".wav" else ["-c:a", "libmp3lame", "-b:a", "192k"] if out.suffix.lower() == ".mp3" else ["-c:a", "aac", "-b:a", "192k"]
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", args.audio, "-af", ",".join(filters), "-ar", "48000"] + codec + [str(out)])
    after = loudness(str(out))
    ok(f"Normalised → {out} (integrated {after.get('integrated_lufs')} LUFS, TP {after.get('true_peak_db')} dBTP)")
    warn("If you trimmed silence, re-run alignment/sync against the NEW file: word timings shift.") if args.trim else None


def cmd_probe(args) -> None:
    print(json.dumps(ffprobe_json(args.audio), indent=2))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("analyze"); p.add_argument("audio"); p.add_argument("--out"); p.add_argument("--beats", action="store_true")
    p.add_argument("--noise-db", type=float); p.add_argument("--min-silence", type=float); p.set_defaults(func=cmd_analyze)
    p = sub.add_parser("normalize"); p.add_argument("audio"); p.add_argument("--out", required=True)
    p.add_argument("--lufs", type=float, default=config()["audio"]["target_lufs"]); p.add_argument("--tp", type=float, default=config()["audio"]["target_true_peak"])
    p.add_argument("--trim", action="store_true"); p.set_defaults(func=cmd_normalize)
    p = sub.add_parser("probe"); p.add_argument("audio"); p.set_defaults(func=cmd_probe)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
