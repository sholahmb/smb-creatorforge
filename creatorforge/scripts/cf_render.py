#!/usr/bin/env python3
"""Automated video production with FFmpeg (Stage 13).

Renders storyboard.json into an MP4: layered 2.5D scenes (background camera
moves via zoompan, character/prop/foreground layers with enter/exit/idle/drift
animation), on-screen text, scene transitions (xfade), voice-over as master
clock, background music with sidechain ducking, SFX, loudness normalisation
(-14 LUFS) and optional burned-in subtitles (ASS via libass, or Pillow fallback).

Subcommands
  check    Report available capabilities (ffmpeg filters, encoders, Pillow, fonts).
  render   Render the video (or an animatic with placeholders / --preview).
  stills   Export one still per scene + a contact sheet for visual review.

Usage
  cf_render.py check
  cf_render.py render PROJECT_DIR [--storyboard 07_storyboard/storyboard.json] [--manifest 05_visual/asset_manifest.json]
               [--out 08_video/final.mp4] [--subtitles 09_subtitles/captions.ass] [--preview] [--no-music]
               [--scenes S01,S02] [--keep-temp]
  cf_render.py stills PROJECT_DIR --video 08_video/final.mp4 [--storyboard ...] [--outdir 08_video/stills]

Storyboard layer reference (all coordinates are fractions of the canvas):
  {"asset_id": "CHAR_KANCIL_001_NEUTRAL", "role": "character",
   "position": {"x": 0.5, "y": 0.92, "anchor": "bottom"}, "scale": 0.45,   # height as fraction of canvas
   "enter": {"type": "slide_left|slide_right|slide_up|slide_down|fade|pop|none", "duration": 0.5, "delay": 0.1},
   "exit":  {"type": "...same...", "duration": 0.4},
   slide_* names the direction of motion: enter slide_right comes in from the left edge moving right;
   exit slide_right leaves through the right edge; slide_up rises from the bottom / leaves through the top.
   "idle": "bob|sway|talk|hover|shake|none", "drift": {"dx": -0.03, "dy": 0},
   "flip": false, "opacity": 1, "fit": "cover|width|height|none", "start": 0.0, "end": 2.5}
  Times are seconds relative to the scene start; enter.delay is added to the layer's own "start".
  scene.on_screen_text: {"text": "...", "style": "title|label|highlight|caption", "position": "top|upper|center|lower|bottom",
   "at": 0.15, "until": 2.0, "enter": {...}}
Camera moves (background): static, push_in, pull_out, pan_left, pan_right, tilt_up, tilt_down,
  ken_burns, ken_burns_reverse, drift; camera.intensity 0.03-0.25; camera.focus {"x":0.5,"y":0.5}.
Transitions (scene.transition_in.type): cut, fade, fadeblack, fadewhite, dissolve, wipeleft,
  wiperight, wipeup, wipedown, slideleft, slideright, slideup, slidedown, circleopen,
  circleclose, radial, smoothleft, smoothright, zoomin, pixelize, hblur.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import (config, fail, find_font, hex_to_rgb, info, load_json, media_duration, ok, pillow_available,  # noqa: E402
                       resolve_format, run, warn, which)

XFADE_TYPES = {"fade", "fadeblack", "fadewhite", "dissolve", "wipeleft", "wiperight", "wipeup", "wipedown", "slideleft",
               "slideright", "slideup", "slidedown", "circleopen", "circleclose", "radial", "smoothleft", "smoothright",
               "zoomin", "pixelize", "hblur", "distance", "fadegrays", "squeezeh", "squeezev", "diagtl", "diagtr"}
ANCHORS = {"center": (0.5, 0.5), "bottom": (0.5, 1.0), "bottom-center": (0.5, 1.0), "top": (0.5, 0.0), "top-center": (0.5, 0.0),
           "left": (0.0, 0.5), "right": (1.0, 0.5), "top-left": (0.0, 0.0), "top-right": (1.0, 0.0), "bottom-left": (0.0, 1.0),
           "bottom-right": (1.0, 1.0)}
FULLFRAME_ROLES = {"midground", "foreground", "atmosphere"}

# ---------------------------------------------------------------------------
# Capabilities
# ---------------------------------------------------------------------------

def capabilities() -> dict:
    cap = {"ffmpeg": bool(which("ffmpeg")), "ffprobe": bool(which("ffprobe")), "pillow": pillow_available(), "font": find_font()}
    if cap["ffmpeg"]:
        filt = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        for f in ("xfade", "zoompan", "subtitles", "drawtext", "sidechaincompress", "loudnorm", "amix", "overlay", "fade"):
            cap[f] = bool(re.search(rf"^\s*\S+\s+{f}\s", filt, re.M))
        enc = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        cap["libx264"] = "libx264" in enc
        ver = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]
        cap["version"] = ver
    return cap


def cmd_check(args) -> None:
    cap = capabilities()
    print(json.dumps(cap, indent=2))
    if not cap["ffmpeg"]:
        warn("FFmpeg not found: install it, or hand the storyboard + assets to an editor (CapCut/Premiere/DaVinci) or a Remotion project.")
    if cap.get("ffmpeg") and not cap.get("xfade"):
        warn("xfade missing (FFmpeg < 4.3): transitions fall back to cuts.")
    if cap.get("ffmpeg") and not cap.get("subtitles"):
        warn("libass missing: subtitles will be burned in with the Pillow fallback (or deliver SRT separately).")

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def fnum(x: float) -> str:
    return f"{x:.5f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x)


def resolve_asset(root: Path, layer: dict, manifest: dict | None) -> Path | None:
    if layer.get("file"):
        p = root / layer["file"]
        return p if p.exists() else None
    if manifest:
        for a in manifest.get("assets", []):
            if a["asset_id"] == layer["asset_id"] and a.get("file"):
                p = root / a["file"]
                if p.exists():
                    return p
    hits = [p for p in (root / "06_assets").rglob(f"{layer['asset_id']}.*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")] \
        if (root / "06_assets").exists() else []
    return hits[0] if hits else None


def image_size(path: Path) -> tuple[int, int]:
    if pillow_available():
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    data = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                           "-of", "json", str(path)]).stdout)
    st = data["streams"][0]
    return int(st["width"]), int(st["height"])


def camera_exprs(cam: dict, n_frames: int) -> tuple[str, str, str]:
    move = cam.get("move") or config()["render"]["default_camera"]["move"]
    I = float(cam.get("intensity", config()["render"]["default_camera"]["intensity"]))
    fx = float((cam.get("focus") or {}).get("x", 0.5))
    fy = float((cam.get("focus") or {}).get("y", 0.5))
    p = f"(on/{max(1, n_frames - 1)})"
    e = f"({p}*{p}*(3-2*{p}))"

    def lerp(a: float, b: float) -> str:
        return fnum(a) if abs(a - b) < 1e-9 else f"({fnum(a)}+({fnum(b - a)})*{e})"

    span = min(0.35, 0.15 + I)
    table = {
        "static": (1.0, 1.0, fx, fx, fy, fy),
        "push_in": (1.0, 1 + I, fx, fx, fy, fy),
        "pull_out": (1 + I, 1.0, fx, fx, fy, fy),
        "pan_left": (1 + I, 1 + I, 0.5 + span, 0.5 - span, fy, fy),
        "pan_right": (1 + I, 1 + I, 0.5 - span, 0.5 + span, fy, fy),
        "tilt_up": (1 + I, 1 + I, fx, fx, 0.5 + span, 0.5 - span),
        "tilt_down": (1 + I, 1 + I, fx, fx, 0.5 - span, 0.5 + span),
        "ken_burns": (1.0, 1 + I, fx - 0.05, fx + 0.05, fy + 0.03, fy - 0.03),
        "ken_burns_reverse": (1 + I, 1.0, fx + 0.05, fx - 0.05, fy - 0.03, fy + 0.03),
        "drift": (1 + I * 0.5, 1 + I * 0.5, 0.42, 0.58, fy, fy),
    }
    if move not in table:
        warn(f"Unknown camera move '{move}', using ken_burns")
        move = "ken_burns"
    z0, z1, x0, x1, y0, y1 = table[move]
    clamp = lambda v: min(1.0, max(0.0, v))
    z = lerp(z0, z1)
    x = f"(iw-iw/zoom)*{lerp(clamp(x0), clamp(x1))}"
    y = f"(ih-ih/zoom)*{lerp(clamp(y0), clamp(y1))}"
    return z, x, y


def motion_exprs(layer: dict, scene_dur: float) -> tuple[str, str]:
    pos = layer.get("position") or {}
    role = layer.get("role", "prop")
    full = role in FULLFRAME_ROLES and layer.get("fit", "cover") != "none"
    px = float(pos.get("x", 0.5))
    py = float(pos.get("y", 0.5 if full else 0.92))
    ax, ay = ANCHORS.get(pos.get("anchor", "center" if full else "bottom"), (0.5, 1.0))
    X = f"(W*{fnum(px)}-w*{fnum(ax)})"
    Y = f"(H*{fnum(py)}-h*{fnum(ay)})"
    lstart = float(layer.get("start", 0.0))
    lend = float(layer.get("end", scene_dur))
    ent = layer.get("enter") or {}
    et = ent.get("type", "none")
    if et not in (None, "none", "fade", "cut"):
        d = max(0.05, float(ent.get("duration", 0.5)))
        dl = lstart + float(ent.get("delay", 0.0))
        pin = f"clip((t-{fnum(dl)})/{fnum(d)},0,1)"
        rem = f"pow(1-{pin},3)"  # 1 → 0 with ease-out
        if et == "slide_left":     # moves leftwards: comes in from the right edge
            X = f"({X}+(W-{X})*{rem})"
        elif et == "slide_right":  # moves rightwards: comes in from the left edge
            X = f"({X}-({X}+w)*{rem})"
        elif et == "slide_up":     # moves upwards: rises from the bottom edge
            Y = f"({Y}+(H-{Y})*{rem})"
        elif et == "slide_down":
            Y = f"({Y}-({Y}+h)*{rem})"
        elif et in ("pop", "rise"):
            Y = f"({Y}+H*0.04*{rem})"
    ex = layer.get("exit") or {}
    xt = ex.get("type", "none")
    if xt not in (None, "none", "fade", "cut"):
        d = max(0.05, float(ex.get("duration", 0.4)))
        st = max(lstart, lend - d)
        pout = f"pow(clip((t-{fnum(st)})/{fnum(d)},0,1),3)"
        if xt == "slide_left":
            X = f"({X}-({X}+w)*{pout})"
        elif xt == "slide_right":
            X = f"({X}+(W-{X})*{pout})"
        elif xt in ("slide_up", "rise"):
            Y = f"({Y}-({Y}+h)*{pout})"
        elif xt == "slide_down":
            Y = f"({Y}+(H-{Y})*{pout})"
        elif xt == "pop":
            Y = f"({Y}+H*0.04*{pout})"
    idle = layer.get("idle")
    itype = idle.get("type") if isinstance(idle, dict) else idle
    amp = float(idle.get("amplitude", 1.0)) if isinstance(idle, dict) else 1.0
    if itype == "bob":
        Y = f"({Y}+H*{fnum(0.006 * amp)}*sin(2*PI*t/2.2))"
    elif itype == "hover":
        Y = f"({Y}+H*{fnum(0.012 * amp)}*sin(2*PI*t/3.0))"
    elif itype == "talk":
        Y = f"({Y}+H*{fnum(0.003 * amp)}*abs(sin(2*PI*t/0.36)))"
    elif itype == "sway":
        X = f"({X}+W*{fnum(0.006 * amp)}*sin(2*PI*t/2.8))"
    elif itype == "shake":
        X = f"({X}+W*{fnum(0.004 * amp)}*sin(t*41)*sin(t*7))"
        Y = f"({Y}+H*{fnum(0.002 * amp)}*sin(t*37))"
    drift = layer.get("drift") or {}
    if drift.get("dx"):
        X = f"({X}+W*{fnum(float(drift['dx']))}*t/{fnum(max(0.1, scene_dur))})"
    if drift.get("dy"):
        Y = f"({Y}+H*{fnum(float(drift['dy']))}*t/{fnum(max(0.1, scene_dur))})"
    return X, Y


def text_png(text: str, style: str, W: int, H: int, out: Path) -> Path | None:
    if not pillow_available():
        return None
    from PIL import Image, ImageDraw, ImageFont
    font_path = find_font()
    portrait = H > W
    base = {"title": 0.062, "label": 0.036, "highlight": 0.05, "caption": 0.042}.get(style, 0.05)
    size = int((H if portrait else H * 1.25) * base)
    font = ImageFont.truetype(font_path, size) if font_path else ImageFont.load_default()
    max_w = int(W * 0.84)
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    words_ = text.split()
    lines, cur = [], ""
    for w in words_:
        cand = (cur + " " + w).strip()
        if dummy.textlength(cand, font=font) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    lh = int(size * 1.18)
    tw = int(max(dummy.textlength(l, font=font) for l in lines)) if lines else 10
    pad = int(size * 0.45)
    img = Image.new("RGBA", (tw + pad * 2, lh * len(lines) + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if style in ("label", "highlight"):
        fill = (255, 212, 0, 235) if style == "highlight" else (0, 0, 0, 170)
        d.rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=int(size * 0.35), fill=fill)
    color = (20, 20, 20, 255) if style == "highlight" else (255, 255, 255, 255)
    stroke = 0 if style in ("label", "highlight") else max(2, size // 12)
    for i, l in enumerate(lines):
        lw = d.textlength(l, font=font)
        d.text(((img.width - lw) / 2, pad + i * lh), l, font=font, fill=color, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


def drawtext_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("'", "’").replace(":", "\\:").replace("%", "\\%")

# ---------------------------------------------------------------------------
# Scene rendering
# ---------------------------------------------------------------------------

def render_scene(sc: dict, root: Path, manifest: dict | None, W: int, H: int, fps: int, n_frames: int, scene_frames: int,
                 tmp: Path, opts: dict, cap: dict) -> Path:
    clip_len = n_frames / fps
    scene_dur = scene_frames / fps
    inputs: list[str] = []
    graph: list[str] = []
    layers = list(sc.get("layers", []))
    bg = next((L for L in layers if L.get("role") == "background"), None)
    ss = float(config()["render"]["background_supersample"])
    if bg:
        layers.remove(bg)
        bg_path = resolve_asset(root, bg, manifest)
    else:
        bg_path = None
    if bg_path:
        inputs += ["-i", str(bg_path)]
        z, x, y = camera_exprs(sc.get("camera") or {}, n_frames)
        SW, SH = int(W * ss) // 2 * 2, int(H * ss) // 2 * 2
        flip = ",hflip" if bg.get("flip") else ""
        graph.append(f"[0:v]scale={SW}:{SH}:force_original_aspect_ratio=increase,crop={SW}:{SH}{flip},setsar=1,"
                     f"zoompan=z='{z}':x='{x}':y='{y}':d={n_frames}:s={W}x{H}:fps={fps},format=yuv420p[base0]")
    else:
        if bg:
            warn(f"{sc['id']}: background {bg['asset_id']} not found — using solid colour.")
        color = config()["render"]["background_color"]
        graph.append(f"color=c={color}:s={W}x{H}:r={fps}:d={fnum(clip_len)},format=yuv420p[base0]")
    base = "base0"
    idx = len(inputs) // 2
    # on-screen text as a layer
    ost = sc.get("on_screen_text")
    if isinstance(ost, str) and ost.strip():
        ost = {"text": ost}
    if isinstance(ost, dict) and ost.get("text"):
        style = ost.get("style", "title")
        png = text_png(ost["text"], style, W, H, tmp / f"{sc['id']}_text.png")
        ypos = {"top": 0.16, "upper": 0.26, "center": 0.45, "middle": 0.45, "lower": 0.62, "bottom": 0.7}.get(ost.get("position", "top"), 0.16)
        tl = {"asset_id": f"TXT_{sc['id']}", "role": "text_overlay", "position": {"x": 0.5, "y": ypos, "anchor": "center"},
              "enter": ost.get("enter", {"type": "pop", "duration": 0.35, "delay": 0.0}),
              "start": float(ost.get("at", 0.15)), "end": float(ost.get("until", scene_dur)), "_png": str(png) if png else None,
              "_text": ost["text"], "_ypos": ypos}
        layers.append(tl)
    count = 0
    for L in layers:
        path = Path(L["_png"]) if L.get("_png") else resolve_asset(root, L, manifest)
        if L.get("role") == "text_overlay" and not path:
            if cap.get("drawtext") and L.get("_text"):
                fontfile = find_font()
                ff = f":fontfile='{fontfile}'" if fontfile else ""
                fs = int(H * (0.055 if H > W else 0.07))
                graph.append(f"[{base}]drawtext=text='{drawtext_escape(L['_text'])}'{ff}:fontsize={fs}:fontcolor=white:borderw={max(2, fs // 12)}:"
                             f"bordercolor=black:x=(w-tw)/2:y=h*{fnum(L['_ypos'])}-th/2:enable='between(t,{fnum(L['start'])},{fnum(L['end'])})'[t{count}]")
                base = f"t{count}"
                count += 1
            continue
        if not path:
            warn(f"{sc['id']}: asset {L['asset_id']} not found — layer skipped (run cf_assets.py placeholders for an animatic).")
            continue
        inputs += ["-loop", "1", "-framerate", str(fps), "-t", fnum(clip_len), "-i", str(path)]
        role = L.get("role", "prop")
        iw, ih = image_size(path)
        fit = L.get("fit", "cover" if role in FULLFRAME_ROLES else ("none" if role == "text_overlay" else "height"))
        if fit == "cover":
            k = max(W / iw, H / ih) * float(L.get("scale", 1.0))
        elif fit == "width":
            k = W / iw * float(L.get("scale", 1.0))
        elif fit == "none":
            k = float(L.get("scale", 1.0))
        else:  # height: scale = fraction of canvas height
            k = H * float(L.get("scale", 0.45 if role == "character" else 0.25)) / ih
        tw, th = max(2, int(iw * k) // 2 * 2), max(2, int(ih * k) // 2 * 2)
        chain = [f"[{idx}:v]format=rgba", f"scale={tw}:{th}"]
        if L.get("flip"):
            chain.append("hflip")
        if float(L.get("opacity", 1.0)) < 1.0:
            chain.append(f"colorchannelmixer=aa={fnum(float(L['opacity']))}")
        lstart = float(L.get("start", 0.0))
        lend = min(float(L.get("end", scene_dur)), clip_len)
        ent = L.get("enter") or {}
        if ent.get("type") not in (None, "none", "cut"):
            d = float(ent.get("duration", 0.4 if ent.get("type") == "fade" else 0.3))
            chain.append(f"fade=t=in:st={fnum(lstart + float(ent.get('delay', 0)))}:d={fnum(d)}:alpha=1")
        ex = L.get("exit") or {}
        if ex.get("type") not in (None, "none", "cut"):
            d = float(ex.get("duration", 0.35))
            chain.append(f"fade=t=out:st={fnum(max(lstart, lend - d))}:d={fnum(d)}:alpha=1")
        graph.append(",".join(chain) + f"[l{count}]")
        X, Y = motion_exprs(L, scene_dur)
        enable = f":enable='between(t,{fnum(lstart)},{fnum(lend if L.get('end') is not None else clip_len)})'" if (lstart > 0 or L.get("end") is not None) else ""
        graph.append(f"[{base}][l{count}]overlay=x='{X}':y='{Y}':eval=frame:eof_action=pass{enable}[b{count}]")
        base = f"b{count}"
        idx += 1
        count += 1
    graph.append(f"[{base}]format=yuv420p,setsar=1[vout]")
    out = tmp / f"{sc['id']}.mp4"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + inputs + [
        "-filter_complex", ";".join(graph), "-map", "[vout]", "-frames:v", str(n_frames), "-r", str(fps),
        "-c:v", "libx264" if cap.get("libx264") else "mpeg4", "-preset", opts["preset"], "-crf", str(opts["crf"]),
        "-pix_fmt", "yuv420p", "-an", str(out)]
    if opts.get("debug"):
        (tmp / f"{sc['id']}.graph.txt").write_text(";\n".join(graph), encoding="utf-8")
    run(cmd)
    return out

# ---------------------------------------------------------------------------
# Final assembly
# ---------------------------------------------------------------------------

def caption_overlays_from_srt(srt: Path, W: int, H: int, tmp: Path) -> list[tuple[Path, float, float]]:
    txt = srt.read_text(encoding="utf-8")
    items = []
    for i, b in enumerate(re.split(r"\n\s*\n", txt.strip())):
        ls = b.strip().splitlines()
        if len(ls) < 3:
            continue
        m = re.match(r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)", ls[1])
        if not m:
            continue
        g = list(map(int, m.groups()))
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        p = text_png(" ".join(ls[2:]), "caption", W, H, tmp / f"cap_{i:03d}.png")
        if p:
            items.append((p, s, e))
    return items


def cmd_render(args) -> None:
    cap = capabilities()
    if not cap["ffmpeg"]:
        fail("FFmpeg is required for rendering. Alternatives: export storyboard + assets to an editor, or use Remotion.")
    root = Path(args.project).resolve()
    sb = load_json(root / args.storyboard)
    manifest = load_json(root / args.manifest) if (root / args.manifest).exists() else None
    fmt = sb.get("format", {})
    W, H = resolve_format(fmt.get("aspect_ratio", "9:16"), fmt.get("width"), fmt.get("height"))
    fps = int(fmt.get("fps") or config()["render"]["fps"])
    rc = config()["render"]
    opts = {"preset": rc["preset"], "crf": rc["crf"], "debug": args.debug}
    if args.preview:
        W, H = int(W * rc["preview_scale"]) // 2 * 2, int(H * rc["preview_scale"]) // 2 * 2
        opts.update(preset=rc["preview_preset"], crf=26)
    scenes = sb["scenes"]
    if args.scenes:
        keep = set(args.scenes.split(","))
        scenes = [s for s in scenes if s["id"] in keep]
    for s in scenes:
        if not isinstance(s.get("start"), (int, float)) or not isinstance(s.get("end"), (int, float)):
            fail(f"{s['id']} has no start/end. Run cf_sync.py retime (with audio) or cf_storyboard.py estimate first.")
    if sb.get("timing_source") == "estimate" and not args.scenes:
        warn("Storyboard timing is an ESTIMATE. For the final video, sync to the real voice-over first (cf_sync.py retime).")
    # frame-quantised timeline
    base_t = scenes[0]["start"] if args.scenes else 0.0
    starts_f = [int(round((s["start"] - base_t) * fps)) for s in scenes]
    end_f = int(round((scenes[-1]["end"] - base_t) * fps))
    bounds = starts_f + [end_f]
    trans = []
    default_tr = sb.get("defaults", {}).get("transition") or rc["default_transition"]
    for i in range(len(scenes)):
        if i + 1 >= len(scenes) or args.scenes:
            trans.append(("cut", 0))
            continue
        t = scenes[i + 1].get("transition_in", default_tr)
        if isinstance(t, str):
            t = {"type": t, "duration": default_tr.get("duration", 0.35)}
        t = t or {"type": "cut"}
        ttype = t.get("type", "cut")
        if ttype not in XFADE_TYPES or not cap.get("xfade"):
            if ttype not in ("cut", None) and ttype not in XFADE_TYPES:
                warn(f"Unknown transition '{ttype}' → cut")
            trans.append(("cut", 0))
            continue
        a_len = bounds[i + 1] - bounds[i]
        b_len = bounds[i + 2] - bounds[i + 1]
        tf = int(round(float(t.get("duration", 0.35)) * fps))
        tf = max(1, min(tf, int(a_len * 0.5), int(b_len * 0.5)))
        trans.append((ttype, tf))
    tmp = Path(tempfile.mkdtemp(prefix="cf_render_"))
    info(f"Rendering {len(scenes)} scene(s) at {W}x{H}@{fps} → temp {tmp}")
    clips = []
    for i, sc in enumerate(scenes):
        scene_frames = bounds[i + 1] - bounds[i]
        n = scene_frames + trans[i][1]
        clips.append(render_scene(sc, root, manifest, W, H, fps, n, scene_frames, tmp, opts, cap))
        print(f"  [scene] {sc['id']} {scene_frames / fps:.2f}s" + (f" + {trans[i][0]} {trans[i][1] / fps:.2f}s" if trans[i][1] else ""))
    total = end_f / fps
    out = (root / args.out) if not Path(args.out).is_absolute() else Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    # --- video chain
    inputs: list[str] = []
    graph: list[str] = []
    for i, c in enumerate(clips):
        inputs += ["-i", str(c)]
        graph.append(f"[{i}:v]fps={fps},format=yuv420p,setsar=1,settb=AVTB[c{i}]")
    cur = "c0"
    for i in range(1, len(clips)):
        ttype, tf = trans[i - 1]
        nxt = f"x{i}"
        if tf > 0:
            graph.append(f"[{cur}][c{i}]xfade=transition={ttype}:duration={fnum(tf / fps)}:offset={fnum(bounds[i] / fps)}[{nxt}]")
        else:
            graph.append(f"[{cur}][c{i}]concat=n=2:v=1:a=0[{nxt}]")
        cur = nxt
    n_in = len(clips)
    # --- subtitles
    sub_path = (root / args.subtitles) if args.subtitles else None
    if sub_path and not sub_path.exists():
        warn(f"Subtitles file not found: {sub_path} — rendering without burned-in captions.")
        sub_path = None
    if sub_path:
        if sub_path.suffix.lower() == ".ass" and cap.get("subtitles"):
            shutil.copy2(sub_path, tmp / "captions.ass")
            fontsdir = Path(find_font() or "").parent if find_font() else None
            fd = f":fontsdir='{fontsdir}'" if fontsdir else ""
            graph.append(f"[{cur}]subtitles=filename=captions.ass{fd}[vs]")
            cur = "vs"
        else:
            srt = sub_path if sub_path.suffix.lower() == ".srt" else sub_path.with_suffix(".srt")
            if not srt.exists():
                warn("libass unavailable and no .srt next to the .ass — captions skipped.")
            else:
                items = caption_overlays_from_srt(srt, W, H, tmp)
                portrait = H > W
                ypos = 1 - config()["subtitles"]["ass"]["margin_v_ratio_portrait" if portrait else "margin_v_ratio_landscape"]
                for k, (png, s, e) in enumerate(items):
                    inputs += ["-loop", "1", "-framerate", str(fps), "-t", fnum(total), "-i", str(png)]
                    graph.append(f"[{cur}][{n_in}:v]overlay=x=(W-w)/2:y=H*{fnum(ypos)}-h:enable='between(t,{fnum(s)},{fnum(e)})'[cap{k}]")
                    cur = f"cap{k}"
                    n_in += 1
                if items and not cap.get("subtitles"):
                    info("Captions burned in with the Pillow fallback (libass unavailable).")
    graph.append(f"[{cur}]format=yuv420p[vfinal]")
    # --- audio chain
    ac = config()["audio"]
    audio = sb.get("audio", {})
    vo = audio.get("voiceover")
    vo_path = (root / vo) if vo else None
    a_labels = []
    if vo_path and vo_path.exists() and not args.scenes:
        vo_dur = media_duration(vo_path)
        if abs(vo_dur - (audio.get("duration_s") or vo_dur)) > ac["sync_tolerance_seconds"]:
            warn(f"Voice-over is {vo_dur:.2f}s but storyboard expects {audio.get('duration_s')}s — re-run cf_sync.py retime.")
        inputs += ["-i", str(vo_path)]
        graph.append(f"[{n_in}:a]aresample=48000,aformat=channel_layouts=stereo,apad[vo0]")
        n_in += 1
        vo_label = "vo0"
    else:
        if not args.scenes:
            warn("No voice-over file found — rendering with silent audio (animatic).")
        graph.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{fnum(total)}[vo0]")
        vo_label = "vo0"
    music = audio.get("music") or {}
    mus_path = (root / music["file"]) if music.get("file") else None
    if mus_path and mus_path.exists() and not args.no_music and not args.scenes:
        inputs += ["-stream_loop", "-1", "-i", str(mus_path)]
        gain = float(music.get("gain_db", ac["music_gain_db"]))
        fo = max(0.0, total - 2.0)
        graph.append(f"[{n_in}:a]aresample=48000,aformat=channel_layouts=stereo,volume={fnum(gain)}dB,atrim=0:{fnum(total)},"
                     f"afade=t=in:st=0:d=0.8,afade=t=out:st={fnum(fo)}:d=2[mu0]")
        n_in += 1
        if music.get("duck", True) and cap.get("sidechaincompress"):
            dk = ac["duck"]
            graph.append(f"[{vo_label}]asplit=2[vo1][vosc]")
            graph.append(f"[mu0][vosc]sidechaincompress=threshold={dk['threshold']}:ratio={dk['ratio']}:attack={dk['attack_ms']}:release={dk['release_ms']}[mu1]")
            vo_label = "vo1"
            a_labels.append("mu1")
        else:
            a_labels.append("mu0")
    elif mus_path and not mus_path.exists():
        warn(f"Music file not found: {mus_path}")
    sfx_n = 0
    if not args.scenes:
        for sc in scenes:
            for fx in sc.get("sfx", []):
                if not fx.get("file"):
                    continue
                p = root / fx["file"]
                if not p.exists():
                    warn(f"{sc['id']}: SFX not found {p}")
                    continue
                at = max(0.0, sc["start"] + float(fx.get("at", 0.0)))
                ms = int(at * 1000)
                inputs += ["-i", str(p)]
                graph.append(f"[{n_in}:a]aresample=48000,aformat=channel_layouts=stereo,volume={fnum(float(fx.get('gain_db', ac['sfx_gain_db'])))}dB,"
                             f"adelay={ms}|{ms}[sfx{sfx_n}]")
                a_labels.append(f"sfx{sfx_n}")
                n_in += 1
                sfx_n += 1
    all_a = [vo_label] + a_labels
    mix = "".join(f"[{l}]" for l in all_a)
    if len(all_a) > 1:
        graph.append(f"{mix}amix=inputs={len(all_a)}:duration=first:dropout_transition=0:normalize=0[amix]")
    else:
        graph.append(f"[{vo_label}]anull[amix]")
    graph.append(f"[amix]atrim=0:{fnum(total)},loudnorm=I={ac['target_lufs']}:TP={ac['target_true_peak']}:LRA={ac['target_lra']},"
                 f"aresample=48000[aout]")
    (tmp / "final.graph.txt").write_text(";\n".join(graph), encoding="utf-8")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + inputs + [
        "-filter_complex", ";".join(graph), "-map", "[vfinal]", "-map", "[aout]",
        "-c:v", "libx264" if cap.get("libx264") else "mpeg4", "-preset", opts["preset"], "-crf", str(opts["crf"]),
        "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", rc["audio_codec"], "-b:a", rc["audio_bitrate"], "-ar", str(rc["audio_rate"]),
        "-movflags", "+faststart", "-t", fnum(total), str(out)]
    proc = subprocess.run(cmd, cwd=str(tmp), capture_output=True, text=True)
    if proc.returncode != 0:
        fail(f"Final assembly failed. Filter graph saved at {tmp / 'final.graph.txt'}\n{proc.stderr[-3000:]}")
    if not args.keep_temp:
        shutil.rmtree(tmp, ignore_errors=True)
    else:
        info(f"Temp files kept at {tmp}")
    dur = media_duration(out)
    ok(f"Rendered {out} ({W}x{H}, {dur:.2f}s, {out.stat().st_size / 1e6:.1f} MB){' [PREVIEW]' if args.preview else ''}")


def cmd_stills(args) -> None:
    root = Path(args.project).resolve()
    sb = load_json(root / args.storyboard)
    video = root / args.video
    if not video.exists():
        fail(f"Video not found: {video}")
    outdir = root / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    paths = []
    for sc in sb["scenes"]:
        if not isinstance(sc.get("start"), (int, float)):
            continue
        t = sc["start"] + (sc["end"] - sc["start"]) * 0.6
        p = outdir / f"{sc['id']}.jpg"
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", fnum(t), "-i", str(video), "-frames:v", "1", "-q:v", "3",
             "-vf", "scale=540:-2", str(p)])
        paths.append((sc["id"], p))
    if pillow_available() and paths:
        from PIL import Image, ImageDraw, ImageFont
        ims = [(sid, Image.open(p)) for sid, p in paths]
        w, h = ims[0][1].size
        cols = min(5, len(ims))
        rows = math.ceil(len(ims) / cols)
        sheet = Image.new("RGB", (cols * w, rows * h), (12, 12, 12))
        fp = find_font()
        font = ImageFont.truetype(fp, max(14, w // 14)) if fp else ImageFont.load_default()
        d = ImageDraw.Draw(sheet)
        for i, (sid, im) in enumerate(ims):
            x, y = (i % cols) * w, (i // cols) * h
            sheet.paste(im, (x, y))
            d.text((x + 10, y + 8), sid, font=font, fill=(255, 230, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        sheet.save(outdir / "contact_sheet.jpg", quality=85)
        ok(f"{len(paths)} stills + contact_sheet.jpg → {outdir}")
    else:
        ok(f"{len(paths)} stills → {outdir}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check"); p.set_defaults(func=cmd_check)
    p = sub.add_parser("render"); p.add_argument("project")
    p.add_argument("--storyboard", default="07_storyboard/storyboard.json"); p.add_argument("--manifest", default="05_visual/asset_manifest.json")
    p.add_argument("--out", default="08_video/final.mp4"); p.add_argument("--subtitles"); p.add_argument("--preview", action="store_true")
    p.add_argument("--no-music", action="store_true"); p.add_argument("--scenes"); p.add_argument("--keep-temp", action="store_true")
    p.add_argument("--debug", action="store_true"); p.set_defaults(func=cmd_render)
    p = sub.add_parser("stills"); p.add_argument("project"); p.add_argument("--video", default="08_video/final.mp4")
    p.add_argument("--storyboard", default="07_storyboard/storyboard.json"); p.add_argument("--outdir", default="08_video/stills")
    p.set_defaults(func=cmd_stills)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
