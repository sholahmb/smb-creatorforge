#!/usr/bin/env python3
"""Thumbnail / cover composer (Stage 15). Requires Pillow.

Composes a background image + optional character cut-out + headline text with
strong outline and an optional highlighted keyword (wrap it in *asterisks*).
Creates layout variants for A/B testing and checks text contrast, word count,
file size and mobile readability.

Usage
  cf_thumbnail.py make --bg 06_assets/backgrounds/BG_RIVER_001.png --cutout 06_assets/characters/CHAR_KANCIL_003_LAUGHING.png \
      --text "Buaya *DITIPU* Kancil?" --preset youtube --variants 3 --outdir 10_thumbnail [--sub "Dongeng 60 detik"] \
      [--accent "#FFD400"] [--font path.ttf] [--guides]
  cf_thumbnail.py check 10_thumbnail/thumbnail_A.png [--preset youtube]

Presets: youtube (1280x720), shorts_cover / reels_cover (1080x1920), square (1080x1080), feed_4x5 (1080x1350).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import config, fail, find_font, hex_to_rgb, ok, pillow_available, warn  # noqa: E402

if not pillow_available():
    fail("Pillow is required: pip install pillow")
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat  # noqa: E402


def luminance(rgb) -> float:
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def cover(im: Image.Image, size: tuple[int, int], focus=(0.5, 0.5)) -> Image.Image:
    W, H = size
    k = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * k + 0.5), int(im.height * k + 0.5)), Image.LANCZOS)
    x = int((im.width - W) * focus[0])
    y = int((im.height - H) * focus[1])
    return im.crop((x, y, x + W, y + H))


def parse_highlight(text: str) -> list[tuple[str, bool]]:
    out = []
    for part in re.split(r"(\*[^*]+\*)", text):
        if not part:
            continue
        if part.startswith("*") and part.endswith("*"):
            out.append((part[1:-1], True))
        else:
            out.append((part, False))
    return out


def layout_lines(tokens: list[tuple[str, bool]], font, max_w: int, draw) -> list[list[tuple[str, bool]]]:
    words_ = []
    for txt, hl in tokens:
        for j, w in enumerate(txt.split()):
            glued = j == 0 and not txt[:1].isspace() and words_ and not w[:1].isalnum()
            if glued:
                pw, phl = words_.pop()
                words_.append((pw + "\u2060" + w, phl) if phl == hl else (pw, phl))
                if phl != hl:
                    words_.append(("\u2060" + w, hl))
            else:
                words_.append((w, hl))
    lines, cur = [], []
    for w in words_:
        cand = " ".join(x[0] for x in cur + [w]).replace(" \u2060", "")
        if draw.textlength(cand, font=font) <= max_w or not cur:
            cur.append(w)
        else:
            lines.append(cur)
            cur = [w]
    if cur:
        lines.append(cur)
    return lines


def draw_headline(canvas: Image.Image, text: str, box: tuple[int, int, int, int], font_path: str | None, accent, align: str, uppercase: bool) -> dict:
    x0, y0, x1, y1 = box
    max_w, max_h = x1 - x0, y1 - y0
    draw = ImageDraw.Draw(canvas)
    tokens = parse_highlight(text.upper() if uppercase else text)
    size = int(max_h * 0.42)
    while size > 18:
        font = ImageFont.truetype(font_path, size) if font_path else ImageFont.load_default()
        lines = layout_lines(tokens, font, max_w, draw)
        lh = int(size * 1.08)
        if len(lines) * lh <= max_h and len(lines) <= 3:
            break
        size = int(size * 0.92)
    stroke = max(3, size // 11)
    total_h = len(lines) * lh
    y = y0 + (max_h - total_h) // 2
    for line in lines:
        line = [(w.replace("\u2060", ""), hl, w.startswith("\u2060")) for w, hl in line]
        widths = [draw.textlength(w + ("" if (k + 1 < len(line) and line[k + 1][2]) else " "), font=font) for k, (w, _, _) in enumerate(line)]
        lw = sum(widths) - draw.textlength(" ", font=font)
        x = x0 if align == "left" else (x1 - lw if align == "right" else x0 + (max_w - lw) / 2)
        for (w, hl, _), ww in zip(line, widths):
            if hl:
                pad = size * 0.12
                tw = draw.textlength(w, font=font)
                draw.rounded_rectangle([x - pad, y + size * 0.02, x + tw + pad, y + size * 1.06], radius=int(size * 0.15), fill=accent)
                draw.text((x, y), w, font=font, fill=(15, 15, 15), stroke_width=0)
            else:
                draw.text((x, y), w, font=font, fill=(255, 255, 255), stroke_width=stroke, stroke_fill=(0, 0, 0))
            x += ww
        y += lh
    return {"font_size": size, "lines": len(lines)}


def make_variant(args, bg, cut, size, layout: str, idx: int, font_path, accent) -> Path:
    W, H = size
    canvas = cover(bg, (W, H)).convert("RGBA") if bg else Image.new("RGBA", (W, H), (*hex_to_rgb(args.bg_color), 255))
    # darken / vignette for text legibility
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    landscape = W >= H
    if landscape:
        side = 0 if layout != "right" else 1
        for i in range(W // 2):
            a = int(150 * (1 - i / (W / 2)))
            xx = i if side == 0 else W - 1 - i
            sd.line([(xx, 0), (xx, H)], fill=(0, 0, 0, a))
    else:
        for i in range(H // 3):
            a = int(160 * (1 - i / (H / 3)))
            sd.line([(0, i), (W, i)], fill=(0, 0, 0, a))
    canvas = Image.alpha_composite(canvas, shade)
    if cut is not None:
        ch = int(H * (0.92 if landscape else 0.55))
        k = ch / cut.height
        c = cut.resize((max(1, int(cut.width * k)), ch), Image.LANCZOS)
        glow = Image.new("RGBA", c.size, (*accent, 0))
        glow.putalpha(c.getchannel("A").filter(ImageFilter.GaussianBlur(max(4, W // 120))).point(lambda v: min(255, int(v * 0.9))))
        if landscape:
            cx = W - c.width - int(W * 0.02) if layout != "right" else int(W * 0.02)
            cy = H - c.height
        else:
            cx, cy = (W - c.width) // 2, H - c.height - int(H * 0.1)
        canvas.alpha_composite(glow, (cx + 6, cy + 6))
        canvas.alpha_composite(c, (cx, cy))
    if landscape:
        text_box = (int(W * 0.05), int(H * 0.1), int(W * 0.58), int(H * 0.9)) if layout != "right" else (int(W * 0.42), int(H * 0.1), int(W * 0.95), int(H * 0.9))
        align = "left" if layout != "right" else "right"
        if layout == "center":
            text_box, align = (int(W * 0.08), int(H * 0.06), int(W * 0.92), int(H * 0.5)), "center"
    else:
        text_box, align = (int(W * 0.08), int(H * 0.12), int(W * 0.92), int(H * 0.36)), "center"
    meta = draw_headline(canvas, args.text, text_box, font_path, accent, align, args.upper)
    if args.sub:
        f2 = ImageFont.truetype(font_path, max(18, int(meta["font_size"] * 0.38))) if font_path else ImageFont.load_default()
        d = ImageDraw.Draw(canvas)
        tw = d.textlength(args.sub, font=f2)
        sx = text_box[0] if align == "left" else (text_box[2] - tw if align == "right" else (W - tw) / 2)
        d.text((sx, text_box[3] - int(H * 0.02)), args.sub, font=f2, fill=accent, stroke_width=3, stroke_fill=(0, 0, 0))
    if args.guides:
        g = ImageDraw.Draw(canvas)
        if landscape:
            g.rectangle([W - int(W * 0.17), H - int(H * 0.17), W - 4, H - 4], outline=(255, 0, 0), width=4)  # duration badge
        else:
            sz = config()["thumbnail"]
            top, bottom = int(H * 0.12), int(H * 0.76)
            g.rectangle([0, top, W - 1, bottom], outline=(0, 255, 0), width=4)
            gh = int(W * 4 / 3)
            g.rectangle([0, (H - gh) // 2, W - 1, (H + gh) // 2], outline=(255, 0, 255), width=3)
    out = Path(args.outdir) / f"{args.basename}_{chr(65 + idx)}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out, optimize=True)
    if out.stat().st_size > config()["thumbnail"]["max_file_mb"] * 1e6:
        jpg = out.with_suffix(".jpg")
        canvas.convert("RGB").save(jpg, quality=90, optimize=True)
        out.unlink()
        out = jpg
    return out


def cmd_make(args) -> None:
    sizes = config()["thumbnail"]["sizes"]
    size = tuple(sizes[args.preset]) if args.preset in sizes else tuple(int(x) for x in args.preset.split("x"))
    bg = Image.open(args.bg).convert("RGB") if args.bg else None
    cut = Image.open(args.cutout).convert("RGBA") if args.cutout else None
    font_path = find_font(args.font)
    if not font_path:
        warn("No TrueType font found; text will look poor. Pass --font path/to/Bold.ttf")
    accent = hex_to_rgb(args.accent)
    n_words = len(re.sub(r"\*", "", args.text).split())
    if n_words > config()["thumbnail"]["max_words_recommended"]:
        warn(f"{n_words} words in headline — thumbnails read best with ≤{config()['thumbnail']['max_words_recommended']} words.")
    layouts = ["left", "right", "center"]
    outs = [make_variant(args, bg, cut, size, layouts[i % 3], i, font_path, accent) for i in range(args.variants)]
    for o in outs:
        ok(f"{o}")
    for o in outs:
        for msg in check_image(o, args.preset):
            warn(f"{o.name}: {msg}")


def check_image(path: Path, preset: str) -> list[str]:
    msgs = []
    im = Image.open(path).convert("RGB")
    sizes = config()["thumbnail"]["sizes"]
    if preset in sizes and tuple(im.size) != tuple(sizes[preset]):
        msgs.append(f"size {im.size} ≠ {tuple(sizes[preset])}")
    mb = path.stat().st_size / 1e6
    if mb > config()["thumbnail"]["max_file_mb"]:
        msgs.append(f"file {mb:.1f} MB > {config()['thumbnail']['max_file_mb']} MB")
    small = im.resize((168, int(168 * im.height / im.width)))
    st = ImageStat.Stat(small)
    if max(st.stddev) < 30:
        msgs.append("low overall contrast at small size (looks flat in the feed)")
    return msgs


def cmd_check(args) -> None:
    msgs = check_image(Path(args.image), args.preset)
    for m in msgs:
        warn(m)
    print("ok" if not msgs else f"{len(msgs)} issue(s)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("make")
    p.add_argument("--bg"); p.add_argument("--bg-color", default="#1B1B2F"); p.add_argument("--cutout"); p.add_argument("--text", required=True)
    p.add_argument("--sub"); p.add_argument("--preset", default="youtube"); p.add_argument("--variants", type=int, default=2)
    p.add_argument("--outdir", default="10_thumbnail"); p.add_argument("--basename", default="thumbnail"); p.add_argument("--accent", default="#FFD400")
    p.add_argument("--font"); p.add_argument("--upper", action="store_true"); p.add_argument("--guides", action="store_true")
    p.set_defaults(func=cmd_make)
    p = sub.add_parser("check"); p.add_argument("image"); p.add_argument("--preset", default="youtube"); p.set_defaults(func=cmd_check)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
