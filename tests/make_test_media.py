#!/usr/bin/env python3
"""Generate synthetic test media for a CreatorForge project (for automated tests only).

- Voice-over: one speech segment per storyboard scene (FFmpeg libflite if available,
  otherwise a modulated tone), joined with short pauses → 04_audio/voiceover.wav
- ElevenLabs-style character alignment JSON for that audio → 04_audio/voiceover.alignment.json
- Music bed and a few SFX files (synth tones/noise) in 04_audio/music and 04_audio/sfx

The output is NOT real narration: it exists so the sync/render pipeline can be
exercised end-to-end without paid APIs.

Usage: make_test_media.py PROJECT_DIR
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "creatorforge" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from cf_common import clean_for_speech, media_duration  # noqa: E402


def ff(*args: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True)


def has_flite() -> bool:
    out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return " flite " in out


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    sb = json.loads((root / "07_storyboard/storyboard.json").read_text(encoding="utf-8"))
    audio_dir = root / "04_audio"
    tmp = audio_dir / "_segments"
    tmp.mkdir(parents=True, exist_ok=True)
    flite = has_flite()
    segs, texts = [], []
    for i, sc in enumerate(sb["scenes"]):
        text = clean_for_speech(sc.get("narration", ""))
        texts.append(sc.get("narration_tagged") or sc.get("narration", ""))
        seg = tmp / f"seg_{i:02d}.wav"
        if flite:
            safe = re.sub(r"[^\w\s.,!?]", " ", text).replace("'", " ")
            ff("-f", "lavfi", "-i", f"flite=text='{safe}':voice=slt", "-ar", "48000", "-ac", "1", str(seg))
        else:
            dur = max(1.0, len(text.split()) / 2.4)
            ff("-f", "lavfi", "-i", f"sine=frequency=220:duration={dur}", "-af", "volume=0.3,tremolo=f=4:d=0.8",
               "-ar", "48000", "-ac", "1", str(seg))
        segs.append(seg)
    gap = 0.35
    silence = tmp / "gap.wav"
    ff("-f", "lavfi", "-i", f"anullsrc=r=48000:cl=mono", "-t", str(gap), str(silence))
    lead = tmp / "lead.wav"
    ff("-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.15", str(lead))
    order = [lead]
    for i, s in enumerate(segs):
        order.append(s)
        if i < len(segs) - 1:
            order.append(silence)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in order), encoding="utf-8")
    vo = audio_dir / "voiceover.wav"
    ff("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(vo))
    # alignment: distribute characters of each tagged text across its segment
    chars, starts, ends = [], [], []
    t = 0.15
    for i, (s, raw) in enumerate(zip(segs, texts)):
        d = media_duration(s)
        body = raw.strip() + (" " if i < len(segs) - 1 else "")
        n = max(1, len(body))
        for k, ch in enumerate(body):
            chars.append(ch)
            starts.append(round(t + d * k / n, 3))
            ends.append(round(t + d * (k + 1) / n, 3))
        t += d + (gap if i < len(segs) - 1 else 0)
    (audio_dir / "voiceover.alignment.json").write_text(json.dumps({"alignment": {
        "characters": chars, "character_start_times_seconds": starts, "character_end_times_seconds": ends}}), encoding="utf-8")
    total = media_duration(vo)
    (audio_dir / "music").mkdir(exist_ok=True)
    (audio_dir / "sfx").mkdir(exist_ok=True)
    ff("-f", "lavfi", "-i", "sine=frequency=262:duration=8", "-f", "lavfi", "-i", "sine=frequency=392:duration=8",
       "-filter_complex", "[0][1]amix=inputs=2,volume=0.4,tremolo=f=1.75:d=0.6,aecho=0.6:0.5:300:0.3", "-ar", "48000", "-ac", "2",
       str(audio_dir / "music/bed.wav"))
    ff("-f", "lavfi", "-i", "anoisesrc=d=0.5:c=pink:a=0.4", "-af", "afade=t=in:d=0.2,afade=t=out:st=0.2:d=0.3,highpass=f=800", str(audio_dir / "sfx/whoosh.wav"))
    ff("-f", "lavfi", "-i", "anoisesrc=d=0.6:c=white:a=0.5", "-af", "afade=t=out:st=0.05:d=0.55,lowpass=f=3000", str(audio_dir / "sfx/splash.wav"))
    ff("-f", "lavfi", "-i", "sine=frequency=300:duration=0.35", "-af", "vibrato=f=12:d=0.9,afade=t=out:st=0.1:d=0.25", str(audio_dir / "sfx/boing.wav"))
    ff("-f", "lavfi", "-i", "sine=frequency=80:duration=0.3", "-af", "afade=t=out:st=0.02:d=0.28,volume=2", str(audio_dir / "sfx/thud.wav"))
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    print(json.dumps({"voiceover": str(vo), "duration_s": round(total, 2), "engine": "flite" if flite else "tone"}))


if __name__ == "__main__":
    main()
