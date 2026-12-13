#!/usr/bin/env python3
"""Optional ElevenLabs API client (stdlib only). Paid calls require --yes.

The skill must get the user's explicit approval before any paid call. Without
--yes, paid subcommands only print a dry-run summary (characters, estimated
credits, request shape) and exit without contacting the API.

Authentication: environment variable ELEVENLABS_API_KEY (or --key-file PATH).
The key is never printed or written to disk by this script.

Subcommands
  models     List models available to the account (free).            GET  /v1/models
  voices     List voices available to the account (free).            GET  /v1/voices
  tts        Text to speech + character timestamps (PAID).           POST /v1/text-to-speech/{voice_id}/with-timestamps
  dialogue   Multi-speaker dialogue + timestamps (PAID).             POST /v1/text-to-dialogue/with-timestamps
  align      Forced alignment of existing audio + transcript (PAID). POST /v1/forced-alignment

Examples
  cf_elevenlabs.py models
  cf_elevenlabs.py voices --search "indonesian"
  cf_elevenlabs.py tts --text-file 03_script/script_elevenlabs.txt --voice-id VOICE --model eleven_v3 --out 04_audio/voiceover.mp3            # dry run
  cf_elevenlabs.py tts --text-file 03_script/script_elevenlabs.txt --voice-id VOICE --model eleven_v3 --out 04_audio/voiceover.mp3 --yes      # real call
  cf_elevenlabs.py align --audio 04_audio/voiceover.mp3 --text-file 03_script/script_clean.md --out 04_audio/alignment.json --yes

Outputs of tts/dialogue: the audio file and <out>.alignment.json (ElevenLabs
character alignment), which cf_sync.py converts into word timings.
Endpoints and fields follow ElevenLabs API docs as of 2026; if a call fails
with 404/422, check https://elevenlabs.io/docs/api-reference and update.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import clean_for_speech, config, fail, info, load_json, ok, read_text, save_json, warn  # noqa: E402

DEFAULT_BASE = "https://api.elevenlabs.io"


def api_key(args) -> str:
    if getattr(args, "key_file", None):
        return Path(args.key_file).read_text(encoding="utf-8").strip()
    key = os.environ.get("ELEVENLABS_API_KEY") or os.environ.get("XI_API_KEY")
    if not key:
        fail("ELEVENLABS_API_KEY is not set. Ask the user to provide it through a secure channel (never paste keys in chat), "
             "or deliver the script for manual use in the ElevenLabs app.")
    return key


def request(args, method: str, path: str, body: dict | None = None, raw: bytes | None = None,
            content_type: str | None = None, query: str = "") -> bytes:
    url = f"{args.base_url.rstrip('/')}{path}{query}"
    headers = {"xi-api-key": api_key(args), "Accept": "application/json"}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif raw is not None:
        data = raw
        headers["Content-Type"] = content_type or "application/octet-stream"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=args.timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1500]
        fail(f"ElevenLabs API {exc.code} on {method} {path}: {detail}")
    except urllib.error.URLError as exc:
        fail(f"Network error contacting ElevenLabs ({exc.reason}). The host may be blocked in this environment.")


def model_meta(model: str) -> dict:
    return config("elevenlabs_models")["models"].get(model, {"credits_per_char": 1.0, "max_chars": 5000, "audio_tags": True})


def dry_run(kind: str, chars: int, model: str, extra: dict) -> None:
    meta = model_meta(model)
    est = round(chars * float(meta.get("credits_per_char", 1.0)))
    print(json.dumps({"dry_run": True, "action": kind, "model": model, "characters": chars,
                      "estimated_credits": est, "max_chars_per_request": meta.get("max_chars"), **extra,
                      "next_step": "Show this to the user. Re-run with --yes only after the user explicitly approves the cost."},
                     ensure_ascii=False, indent=2))


def cmd_models(args) -> None:
    data = json.loads(request(args, "GET", "/v1/models"))
    for m in data:
        langs = len(m.get("languages", []) or [])
        print(f"- {m.get('model_id')}: {m.get('name')} | langs {langs} | tts {m.get('can_do_text_to_speech')} | "
              f"max_chars(free/sub) {m.get('max_characters_request_free_user')}/{m.get('max_characters_request_subscribed_user')}")
    if args.out:
        save_json(args.out, data)


def cmd_voices(args) -> None:
    data = json.loads(request(args, "GET", "/v1/voices"))
    voices = data.get("voices", [])
    q = (args.search or "").lower()
    rows = []
    for v in voices:
        labels = v.get("labels") or {}
        hay = json.dumps(v, ensure_ascii=False).lower()
        if q and q not in hay:
            continue
        rows.append(v)
        print(f"- {v.get('name')} | id {v.get('voice_id')} | {labels.get('gender', '')} {labels.get('age', '')} "
              f"{labels.get('accent', '')} {labels.get('description', '')} {labels.get('use_case', '')}".rstrip())
    if args.out:
        save_json(args.out, rows)
    info(f"{len(rows)} voice(s)")


def _write_audio_and_alignment(resp: dict, out: Path) -> None:
    audio_b64 = resp.get("audio_base64") or resp.get("audio")
    if not audio_b64:
        fail(f"Unexpected response (no audio_base64). Keys: {list(resp)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(base64.b64decode(audio_b64))
    meta = {k: v for k, v in resp.items() if k not in ("audio_base64", "audio")}
    align_path = out.with_suffix(".alignment.json")
    save_json(align_path, meta)
    ok(f"Audio → {out}\nAlignment → {align_path}")


def cmd_tts(args) -> None:
    raw = read_text(args.text_file)
    text = raw if model_meta(args.model).get("audio_tags", True) else clean_for_speech(raw)
    text = "\n".join(l for l in text.splitlines() if not l.strip().upper().startswith("SPEAKER:"))
    meta = model_meta(args.model)
    if meta.get("max_chars") and len(text) > meta["max_chars"]:
        fail(f"{len(text)} chars > {meta['max_chars']} limit for {args.model}. Split with cf_voice.py chunk.")
    body = {"text": text, "model_id": args.model}
    if args.language_code:
        body["language_code"] = args.language_code
    if args.settings:
        body["voice_settings"] = json.loads(args.settings) if args.settings.strip().startswith("{") else \
            config("elevenlabs_models")["voice_settings_presets"][args.settings]
        body["voice_settings"] = {k: v for k, v in body["voice_settings"].items() if k != "note"}
    if args.seed is not None:
        body["seed"] = args.seed
    if not args.yes:
        dry_run("tts", len(text), args.model, {"voice_id": args.voice_id, "output_format": args.output_format,
                                                "voice_settings": body.get("voice_settings")})
        return
    resp = json.loads(request(args, "POST", f"/v1/text-to-speech/{args.voice_id}/with-timestamps", body=body,
                              query=f"?output_format={args.output_format}"))
    _write_audio_and_alignment(resp, Path(args.out))


def cmd_dialogue(args) -> None:
    spec = load_json(args.json)
    body = spec.get("request_body", spec)
    if args.model:
        body["model_id"] = args.model
    bad = [i for i in body.get("inputs", []) if str(i.get("voice_id", "")).startswith("<VOICE_ID")]
    if bad:
        fail("Some turns have no voice_id. Rebuild with cf_voice.py dialogue --voices NAME=voice_id,...")
    chars = sum(len(i["text"]) for i in body.get("inputs", []))
    if not args.yes:
        dry_run("dialogue", chars, body.get("model_id", "eleven_v3"), {"turns": len(body.get("inputs", []))})
        return
    resp = json.loads(request(args, "POST", "/v1/text-to-dialogue/with-timestamps", body=body,
                              query=f"?output_format={args.output_format}"))
    _write_audio_and_alignment(resp, Path(args.out))


def cmd_align(args) -> None:
    text = clean_for_speech(read_text(args.text_file))
    audio = Path(args.audio)
    if not audio.exists():
        fail(f"Audio not found: {audio}")
    if not args.yes:
        size_mb = audio.stat().st_size / 1e6
        print(json.dumps({"dry_run": True, "action": "forced_alignment", "audio": str(audio), "audio_mb": round(size_mb, 2),
                          "transcript_chars": len(text), "billing_note": "Billed like Speech to Text (per audio duration). Confirm with the user.",
                          "free_alternatives": ["cf_sync.py with --analysis (pause-based)", "local whisper/faster-whisper word timestamps if installed"]},
                         indent=2))
        return
    boundary = uuid.uuid4().hex
    parts = []
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"text\"\r\n\r\n".encode() + text.encode("utf-8") + b"\r\n")
    parts.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{audio.name}\"\r\n"
                  f"Content-Type: application/octet-stream\r\n\r\n").encode() + audio.read_bytes() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    resp = json.loads(request(args, "POST", "/v1/forced-alignment", raw=b"".join(parts),
                              content_type=f"multipart/form-data; boundary={boundary}"))
    save_json(args.out, resp)
    ok(f"Forced alignment → {args.out} ({len(resp.get('words', []))} words)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", default=os.environ.get("ELEVENLABS_BASE_URL", DEFAULT_BASE))
    ap.add_argument("--key-file")
    ap.add_argument("--timeout", type=int, default=180)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("models"); p.add_argument("--out"); p.set_defaults(func=cmd_models)
    p = sub.add_parser("voices"); p.add_argument("--search"); p.add_argument("--out"); p.set_defaults(func=cmd_voices)
    p = sub.add_parser("tts")
    p.add_argument("--text-file", required=True); p.add_argument("--voice-id", required=True)
    p.add_argument("--model", default="eleven_v3"); p.add_argument("--out", required=True)
    p.add_argument("--output-format", default="mp3_44100_128"); p.add_argument("--language-code")
    p.add_argument("--settings", help="preset name from config or JSON object"); p.add_argument("--seed", type=int)
    p.add_argument("--yes", action="store_true", help="user approved the paid call")
    p.set_defaults(func=cmd_tts)
    p = sub.add_parser("dialogue")
    p.add_argument("--json", required=True); p.add_argument("--model"); p.add_argument("--out", required=True)
    p.add_argument("--output-format", default="mp3_44100_128"); p.add_argument("--yes", action="store_true")
    p.set_defaults(func=cmd_dialogue)
    p = sub.add_parser("align")
    p.add_argument("--audio", required=True); p.add_argument("--text-file", required=True); p.add_argument("--out", required=True)
    p.add_argument("--yes", action="store_true")
    p.set_defaults(func=cmd_align)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
