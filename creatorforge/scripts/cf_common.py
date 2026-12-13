#!/usr/bin/env python3
"""Shared helpers for CreatorForge scripts (stdlib only).

Every cf_*.py script imports this module. It provides:
- paths to the skill's config/ and schemas/ folders
- JSON load/save helpers with friendly errors
- text utilities: audio-tag stripping, speaker parsing, tokenizing, sentence splitting
- a tiny JSON-Schema subset validator (no third-party dependency)
- small console helpers (status lines that read well in a chat transcript)
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Any, Iterable

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
CONFIG_DIR = SKILL_DIR / "config"
SCHEMA_DIR = SKILL_DIR / "schemas"
TEMPLATE_DIR = SKILL_DIR / "templates"

# ---------------------------------------------------------------------------
# Console helpers
# ---------------------------------------------------------------------------

def info(msg: str) -> None:
    print(f"[i] {msg}")


def ok(msg: str) -> None:
    print(f"[ok] {msg}")


def warn(msg: str) -> None:
    print(f"[warn] {msg}", file=sys.stderr)


def fail(msg: str, code: int = 1) -> "NoReturn":  # type: ignore[name-defined]
    print(f"[error] {msg}", file=sys.stderr)
    sys.exit(code)


def now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).astimezone().replace(microsecond=0).isoformat()


def today() -> str:
    return _dt.date.today().isoformat()

# ---------------------------------------------------------------------------
# JSON / config
# ---------------------------------------------------------------------------

def load_json(path: str | os.PathLike, default: Any = None) -> Any:
    p = Path(path)
    if not p.exists():
        if default is not None:
            return default
        fail(f"File not found: {p}")
    try:
        with p.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in {p}: line {exc.lineno} col {exc.colno}: {exc.msg}")


def save_json(path: str | os.PathLike, data: Any) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    tmp.replace(p)
    return p


def write_text(path: str | os.PathLike, text: str) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def read_text(path: str | os.PathLike) -> str:
    p = Path(path)
    if not p.exists():
        fail(f"File not found: {p}")
    return p.read_text(encoding="utf-8")


_CONFIG_CACHE: dict[str, Any] = {}


def config(name: str = "defaults") -> dict:
    """Load config/<name>.json (cached)."""
    if name not in _CONFIG_CACHE:
        _CONFIG_CACHE[name] = load_json(CONFIG_DIR / f"{name}.json")
    return _CONFIG_CACHE[name]


def resolve_format(aspect: str, width: int | None = None, height: int | None = None) -> tuple[int, int]:
    if width and height:
        return int(width), int(height)
    fmts = config()["formats"]
    if aspect in fmts:
        return fmts[aspect]["width"], fmts[aspect]["height"]
    m = re.match(r"^(\d+):(\d+)$", aspect or "")
    if not m:
        return 1080, 1920
    a, b = int(m.group(1)), int(m.group(2))
    if a >= b:
        h = 1080
        w = int(round(h * a / b / 2) * 2)
    else:
        w = 1080
        h = int(round(w * b / a / 2) * 2)
    return w, h

# ---------------------------------------------------------------------------
# Text utilities
# ---------------------------------------------------------------------------

AUDIO_TAG_RE = re.compile(r"\[(?!\d)([^\[\]\n]{1,60})\]")
SSML_BREAK_RE = re.compile(r"<break\s+time=\"?([0-9.]+)\s*(m?s)\"?\s*/?>", re.I)
SSML_ANY_RE = re.compile(r"</?[a-zA-Z][^>]{0,200}>")
SPEAKER_RE = re.compile(r"^\s*(?:SPEAKER\s*:\s*)?([A-Z][A-Z0-9 _.'-]{0,40})\s*:\s*(.*)$")
SPEAKER_LINE_RE = re.compile(r"^\s*SPEAKER\s*:\s*([^\n]+?)\s*$", re.I)
MD_NOISE_RE = re.compile(r"(^#+\s.*$)|(^>\s?)|(\*\*|__|`)", re.M)


def strip_audio_tags(text: str) -> str:
    """Remove [audio tags] and SSML breaks; keep punctuation and line breaks."""
    out = AUDIO_TAG_RE.sub("", text)
    out = SSML_BREAK_RE.sub(" ", out)
    out = SSML_ANY_RE.sub("", out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r" +([,.!?;:])", r"\1", out)
    out = "\n".join(line.strip() for line in out.splitlines())
    return out.strip()


def find_audio_tags(text: str) -> list[str]:
    return [m.group(1).strip() for m in AUDIO_TAG_RE.finditer(text)]


def parse_speaker_blocks(text: str) -> list[dict]:
    """Parse a dialogue script.

    Supports two layouts:
        SPEAKER: KANCIL            KANCIL: [curious] text...
        [curious] text...
    Lines before any speaker label belong to speaker None (narrator).
    Returns [{"speaker": str|None, "text": str}] with consecutive lines merged.
    """
    blocks: list[dict] = []
    current: str | None = None
    buf: list[str] = []

    def flush():
        nonlocal buf
        joined = "\n".join(buf).strip()
        if joined:
            blocks.append({"speaker": current, "text": joined})
        buf = []

    for raw in text.splitlines():
        line = raw.rstrip()
        m_label = SPEAKER_LINE_RE.match(line)
        if m_label:
            flush()
            current = m_label.group(1).strip().upper()
            continue
        m_inline = re.match(r"^\s*([A-Z][A-Z0-9_]{1,30})\s*:\s+(.+)$", line)
        if m_inline and not line.strip().startswith("["):
            flush()
            current = m_inline.group(1).strip().upper()
            buf.append(m_inline.group(2))
            continue
        if not line.strip():
            if buf:
                buf.append("")
            continue
        buf.append(line)
    flush()
    return blocks


def remove_speaker_labels(text: str) -> str:
    return "\n\n".join(b["text"] for b in parse_speaker_blocks(text))


def clean_for_speech(text: str) -> str:
    """Text as it will be spoken: no tags, no speaker labels, no markdown."""
    t = MD_NOISE_RE.sub("", text)
    t = remove_speaker_labels(t)
    return strip_audio_tags(t)


def normalize_token(tok: str) -> str:
    tok = unicodedata.normalize("NFKD", tok)
    tok = "".join(ch for ch in tok if not unicodedata.combining(ch))
    tok = tok.lower()
    tok = re.sub(r"[^\w]+", "", tok, flags=re.UNICODE)
    return tok


WORD_RE = re.compile(r"[\w\u00C0-\u024F\u1E00-\u1EFF'’-]+", re.UNICODE)


def words(text: str) -> list[str]:
    return [w for w in WORD_RE.findall(text) if any(ch.isalnum() for ch in w)]


def word_count(text: str) -> int:
    return len(words(text))


SENT_SPLIT_RE = re.compile(r"(?<=[.!?…])[\"”’)]*\s+|\n{2,}")


def sentences(text: str) -> list[str]:
    parts = [s.strip() for s in SENT_SPLIT_RE.split(text.replace("\r", "")) if s and s.strip()]
    out: list[str] = []
    for p in parts:
        out.extend([x.strip() for x in p.split("\n") if x.strip()])
    return out


def slugify(text: str, max_len: int = 60) -> str:
    t = unicodedata.normalize("NFKD", text)
    t = "".join(ch for ch in t if not unicodedata.combining(ch)).lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    t = re.sub(r"-{2,}", "-", t)
    return (t[:max_len].rstrip("-")) or "project"


def fmt_ts(seconds: float, sep: str = ",") -> str:
    if seconds < 0:
        seconds = 0
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def fmt_clock(seconds: float) -> str:
    seconds = max(0.0, seconds)
    m, s = divmod(seconds, 60)
    return f"{int(m)}:{s:04.1f}"

# ---------------------------------------------------------------------------
# External tools
# ---------------------------------------------------------------------------

def which(name: str) -> str | None:
    return shutil.which(name)


def run(cmd: list[str], check: bool = True, capture: bool = True, timeout: int | None = None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, check=check, capture_output=capture, text=True, timeout=timeout)
    except FileNotFoundError:
        fail(f"Command not found: {cmd[0]}")
    except subprocess.CalledProcessError as exc:
        tail = (exc.stderr or "")[-3000:]
        fail(f"Command failed ({exc.returncode}): {' '.join(cmd[:6])} ...\n{tail}")


def ffprobe_json(path: str | os.PathLike) -> dict:
    if not which("ffprobe"):
        fail("ffprobe not found. Install FFmpeg (https://ffmpeg.org/download.html).")
    res = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    return json.loads(res.stdout or "{}")


def media_duration(path: str | os.PathLike) -> float:
    data = ffprobe_json(path)
    try:
        return float(data["format"]["duration"])
    except (KeyError, ValueError, TypeError):
        for st in data.get("streams", []):
            if "duration" in st:
                return float(st["duration"])
    fail(f"Could not read duration of {path}")


def pillow_available() -> bool:
    try:
        import PIL  # noqa: F401
        return True
    except Exception:
        return False


FONT_CANDIDATES = [
    # Bold sans fonts first (good for captions/thumbnails)
    "Montserrat-ExtraBold.ttf", "Montserrat-Bold.ttf", "Poppins-ExtraBold.ttf", "Poppins-Bold.ttf",
    "Inter-ExtraBold.otf", "Inter-Bold.otf", "InterDisplay-Bold.otf", "Inter-Bold.ttf",
    "Anton-Regular.ttf", "BebasNeue-Regular.ttf", "Arial Bold.ttf", "arialbd.ttf",
    "LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf", "FreeSansBold.ttf", "NotoSans-Bold.ttf",
]
FONT_DIRS = [
    Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), Path.home() / ".fonts",
    Path.home() / ".local/share/fonts", Path("/Library/Fonts"), Path("/System/Library/Fonts"),
    Path.home() / "Library/Fonts", Path("C:/Windows/Fonts"), SKILL_DIR / "templates" / "fonts",
]


def find_font(preferred: str | None = None) -> str | None:
    if preferred and Path(preferred).exists():
        return str(preferred)
    names = ([preferred] if preferred else []) + FONT_CANDIDATES
    index: dict[str, str] = {}
    for d in FONT_DIRS:
        if d.exists():
            for f in d.rglob("*"):
                if f.suffix.lower() in (".ttf", ".otf"):
                    index.setdefault(f.name.lower(), str(f))
    for n in names:
        if n and n.lower() in index:
            return index[n.lower()]
    # any bold font
    for name, path in index.items():
        if "bold" in name:
            return path
    return next(iter(index.values()), None)


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)

# ---------------------------------------------------------------------------
# Minimal JSON Schema validator (subset of draft 2020-12)
# ---------------------------------------------------------------------------

_TYPE_MAP = {
    "object": dict,
    "array": list,
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "null": type(None),
}


def _type_ok(value: Any, typ: str) -> bool:
    if typ == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if typ == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if typ == "boolean":
        return isinstance(value, bool)
    py = _TYPE_MAP.get(typ)
    return isinstance(value, py) if py else True


def _resolve_ref(ref: str, root: dict) -> dict:
    if not ref.startswith("#/"):
        return {}
    node: Any = root
    for part in ref[2:].split("/"):
        node = node.get(part, {}) if isinstance(node, dict) else {}
    return node if isinstance(node, dict) else {}


def validate_schema(data: Any, schema: dict, path: str = "$", root: dict | None = None) -> list[str]:
    """Return a list of human-readable errors (empty list = valid)."""
    root = root or schema
    errors: list[str] = []
    if "$ref" in schema:
        schema = {**_resolve_ref(schema["$ref"], root), **{k: v for k, v in schema.items() if k != "$ref"}}
    typ = schema.get("type")
    if typ is not None:
        types = typ if isinstance(typ, list) else [typ]
        if not any(_type_ok(data, t) for t in types):
            errors.append(f"{path}: expected {'/'.join(types)}, got {type(data).__name__}")
            return errors
    if "enum" in schema and data not in schema["enum"]:
        errors.append(f"{path}: value {data!r} not in {schema['enum']}")
    if isinstance(data, str):
        if "minLength" in schema and len(data) < schema["minLength"]:
            errors.append(f"{path}: string shorter than {schema['minLength']}")
        if "maxLength" in schema and len(data) > schema["maxLength"]:
            errors.append(f"{path}: string longer than {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], data):
            errors.append(f"{path}: {data!r} does not match pattern {schema['pattern']}")
    if isinstance(data, (int, float)) and not isinstance(data, bool):
        if "minimum" in schema and data < schema["minimum"]:
            errors.append(f"{path}: {data} < minimum {schema['minimum']}")
        if "maximum" in schema and data > schema["maximum"]:
            errors.append(f"{path}: {data} > maximum {schema['maximum']}")
    if isinstance(data, dict):
        for req in schema.get("required", []):
            if req not in data:
                errors.append(f"{path}: missing required field '{req}'")
        props = schema.get("properties", {})
        for key, value in data.items():
            if key in props:
                errors.extend(validate_schema(value, props[key], f"{path}.{key}", root))
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unexpected field '{key}'")
    if isinstance(data, list):
        if "minItems" in schema and len(data) < schema["minItems"]:
            errors.append(f"{path}: needs at least {schema['minItems']} items")
        if "maxItems" in schema and len(data) > schema["maxItems"]:
            errors.append(f"{path}: allows at most {schema['maxItems']} items")
        if "items" in schema:
            for i, item in enumerate(data):
                errors.extend(validate_schema(item, schema["items"], f"{path}[{i}]", root))
    return errors


def load_schema(name: str) -> dict:
    return load_json(SCHEMA_DIR / f"{name}.schema.json")


def md_table(headers: list[str], rows: Iterable[Iterable[Any]]) -> str:
    def cell(v: Any) -> str:
        return str(v).replace("|", "\\|").replace("\n", " ")
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(cell(c) for c in r) + " |")
    return "\n".join(lines)
