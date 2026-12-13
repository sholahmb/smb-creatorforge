#!/usr/bin/env python3
"""Visual asset manifest tools (Stage 8-9).

Subcommands
  sync          Make the manifest and storyboard agree: every asset_id used in
                storyboard layers gets a manifest entry (stub if missing) and
                every manifest asset gets its `scenes` list refreshed.
  check         Validate naming, required prompt fields, file existence,
                transparency (PNG alpha) and resolution of generated/uploaded
                files. Prints a status table; exit 2 on errors with --strict.
  placeholders  Create labelled placeholder images for missing assets so an
                animatic can be rendered before final art exists (needs Pillow;
                characters get a transparent background).
  prompts       Export image prompts for a generator: generic | midjourney |
                sdxl | flux | dalle | ideogram | openai | chatgpt. Writes Markdown + CSV + JSON.
                chatgpt = manual use in the ChatGPT app: natural-language prompts,
                orientation, reference-image instruction, transparency fallback,
                plus chatgpt_session_starter.txt and a step-by-step guide.
  set-status    Set status of one or more assets (e.g. approve a reference sheet).
  link          Attach an uploaded/generated file to an asset id and set status.
  cutout        Remove a flat/green-screen background from a generated image
                (for generators without transparency): key colour from the
                border (auto) or --color, flood (keeps interior pixels of the
                same colour, e.g. white eyes) or global keying, green despill,
                feathered edge, optional --trim. Pillow only.

Usage
  cf_assets.py sync 05_visual/asset_manifest.json 07_storyboard/storyboard.json
  cf_assets.py check 05_visual/asset_manifest.json --root PROJECT_DIR
  cf_assets.py placeholders 05_visual/asset_manifest.json --root PROJECT_DIR [--only-missing]
  cf_assets.py prompts 05_visual/asset_manifest.json --generator midjourney --outdir 05_visual/prompts
  cf_assets.py prompts 05_visual/asset_manifest.json --generator chatgpt --outdir 05_visual/prompts
  cf_assets.py set-status 05_visual/asset_manifest.json REF_KANCIL_001_SHEET approved
  cf_assets.py link 05_visual/asset_manifest.json CHAR_KANCIL_001_NEUTRAL path/to/file.png --root PROJECT_DIR --status uploaded
  cf_assets.py cutout raw/kancil_green.png --out 06_assets/characters/CHAR_KANCIL_001_NEUTRAL.png [--color auto|#00FF00]
               [--tolerance 60] [--softness 30] [--mode auto|flood|global] [--feather 1.0] [--trim 24]

Asset IDs: PREFIX_SUBJECT_NNN_VARIANT, e.g. CHAR_KANCIL_001_NEUTRAL,
BG_RIVERBANK_001, FG_LEAVES_001, PROP_STONE_001, FX_SPLASH_001.
File names are <ASSET_ID>.png inside 06_assets/<category folder>/.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import (config, fail, find_font, load_json, load_schema, md_table, ok, pillow_available, save_json,  # noqa: E402
                       validate_schema, warn, write_text)

ROLE_TO_CATEGORY = {"background": "background", "midground": "midground", "foreground": "foreground", "character": "character",
                    "prop": "prop", "vfx": "vfx", "atmosphere": "atmosphere", "diagram": "diagram", "text_overlay": "text_overlay",
                    "branding": "branding"}
TRANSPARENT_CATEGORIES = {"character", "expression", "pose", "prop", "foreground", "midground", "vfx", "atmosphere", "text_overlay", "branding"}


def default_file(asset: dict) -> str:
    folder = config()["naming"]["category_folder"].get(asset["category"], "misc")
    return f"06_assets/{folder}/{asset['asset_id']}.png"


def cmd_sync(args) -> None:
    man = load_json(args.manifest)
    sb = load_json(args.storyboard)
    assets = {a["asset_id"]: a for a in man.setdefault("assets", [])}
    used: dict[str, set] = {}
    roles: dict[str, str] = {}
    for sc in sb["scenes"]:
        for L in sc.get("layers", []):
            used.setdefault(L["asset_id"], set()).add(sc["id"])
            roles[L["asset_id"]] = L.get("role", "prop")
    added = 0
    for aid, scenes in used.items():
        if aid not in assets:
            cat = ROLE_TO_CATEGORY.get(roles[aid], "prop")
            stub = {"asset_id": aid, "category": cat, "description": "TODO", "story_function": "", "scenes": sorted(scenes),
                    "prompt": "TODO", "negative_prompt": "", "transparent": cat in TRANSPARENT_CATEGORIES, "status": "planned"}
            stub["file"] = default_file(stub)
            man["assets"].append(stub)
            assets[aid] = stub
            added += 1
    for aid, a in assets.items():
        a["scenes"] = sorted(used.get(aid, set()) | set(a.get("scenes", []) if not args.reset_scenes else set()))
        a.setdefault("file", default_file(a))
    unused = [aid for aid in assets if aid not in used and assets[aid]["category"] not in ("thumbnail", "branding", "reference_sheet")]
    save_json(args.manifest, man)
    ok(f"Manifest synced: {len(used)} asset(s) used in storyboard, {added} stub(s) added.")
    if unused:
        warn(f"In manifest but not used by any scene: {', '.join(unused)} (fine for reference sheets/variants; otherwise remove).")
    if added:
        warn("Stubs need description + prompt before generation.")


def image_info(path: Path) -> dict:
    if not pillow_available():
        return {}
    from PIL import Image
    with Image.open(path) as im:
        info = {"size": im.size, "mode": im.mode}
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            alpha = im.convert("RGBA").getchannel("A")
            lo, hi = alpha.getextrema()
            info["has_transparency"] = lo < 250
            # corners transparent?
            w, h = im.size
            corners = [alpha.getpixel((0, 0)), alpha.getpixel((w - 1, 0)), alpha.getpixel((0, h - 1)), alpha.getpixel((w - 1, h - 1))]
            info["transparent_corners"] = sum(1 for c in corners if c < 20)
            # touching edges? (subject cut off)
            bbox = alpha.point(lambda v: 255 if v > 20 else 0).getbbox()
            info["alpha_bbox"] = bbox
            if bbox:
                info["touches_edge"] = bbox[0] == 0 or bbox[1] == 0 or bbox[2] == w or bbox[3] == h
        else:
            info["has_transparency"] = False
        return info


def cmd_check(args) -> None:
    man = load_json(args.manifest)
    errs = validate_schema(man, load_schema("asset_manifest"))
    root = Path(args.root)
    regex = re.compile(config()["naming"]["asset_id_regex"])
    rows = []
    problems = 0
    ids = [a.get("asset_id") for a in man.get("assets", [])]
    dups = {i for i in ids if ids.count(i) > 1}
    for d in dups:
        errs.append(f"duplicate asset_id {d}")
    char_ids = {c["id"] for c in man.get("characters", [])}
    for a in man.get("assets", []):
        notes = []
        aid = a.get("asset_id", "?")
        if not regex.match(aid):
            notes.append("bad id")
        if a.get("prompt", "TODO").strip() in ("", "TODO"):
            notes.append("no prompt")
        if a.get("category") in ("character", "expression", "pose") and a.get("character_ref") not in char_ids:
            notes.append("character_ref not in characters[]")
        f = root / a.get("file", default_file(a))
        exists = f.exists()
        status = a.get("status", "planned")
        if exists:
            if Path(f).name.rsplit(".", 1)[0] != aid:
                notes.append("file name ≠ asset_id")
            inf = image_info(f)
            if inf:
                want_t = a.get("transparent", a.get("category") in TRANSPARENT_CATEGORIES)
                if want_t and not inf.get("has_transparency"):
                    notes.append("needs transparent background")
                if want_t and inf.get("touches_edge"):
                    notes.append("subject touches canvas edge (cut off?)")
                if a.get("resolution") and status != "placeholder":
                    tw, th = (int(x) for x in a["resolution"].split("x"))
                    w, h = inf["size"]
                    if w < tw * 0.75 or h < th * 0.75:
                        notes.append(f"low-res {w}x{h} < {a['resolution']}")
                    elif abs(w / h - tw / th) > 0.05 and a.get("category") in ("background", "thumbnail"):
                        notes.append(f"aspect {w}x{h} ≠ {a['resolution']}")
        elif status in ("generated", "uploaded", "approved"):
            notes.append("status says ready but file missing")
        if notes:
            problems += 1
        rows.append([aid, a.get("category"), status, "yes" if exists else "-", ", ".join(a.get("scenes", [])) or "-", "; ".join(notes) or "ok"])
    print(md_table(["Asset", "Kategori", "Status", "File", "Scene", "Catatan"], rows))
    total = len(rows)
    present = sum(1 for r in rows if r[3] == "yes")
    print(f"\n{present}/{total} file tersedia; {problems} aset perlu perhatian.")
    for e in errs:
        print(f"[schema] {e}")
    if args.strict and (errs or problems):
        sys.exit(2)


def _color_for(text: str) -> tuple[int, int, int]:
    h = hashlib.md5(text.encode()).digest()
    return (60 + h[0] % 150, 60 + h[1] % 150, 60 + h[2] % 150)


def cmd_placeholders(args) -> None:
    if not pillow_available():
        fail("Pillow is required (pip install pillow).")
    from PIL import Image, ImageDraw, ImageFont
    man = load_json(args.manifest)
    root = Path(args.root)
    font_path = find_font()
    made = 0
    for a in man.get("assets", []):
        f = root / a.setdefault("file", default_file(a))
        if f.exists() and args.only_missing:
            continue
        if f.exists() and a.get("status") not in (None, "planned", "prompted", "placeholder"):
            continue
        res = a.get("resolution")
        cat = a["category"]
        if res:
            w, h = (int(x) for x in res.split("x"))
        elif cat == "background":
            w, h = (1080, 1920) if man.get("defaults", {}).get("aspect_ratio", "9:16") == "9:16" else (1920, 1080)
        elif cat in ("character", "expression", "pose"):
            w, h = 900, 1200
        else:
            w, h = 600, 600
        scale = min(1.0, 1600 / max(w, h))
        w, h = int(w * scale), int(h * scale)
        col = _color_for(a.get("character_ref") or a["asset_id"].split("_")[1])
        transparent = a.get("transparent", cat in TRANSPARENT_CATEGORIES)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0) if transparent else (*col, 255))
        d = ImageDraw.Draw(im)
        if transparent:
            if cat == "foreground":
                # frame-like edge elements, centre left empty (like real foreground foliage)
                band = int(w * 0.14)
                for box in ([0, 0, band, h], [w - band, 0, w, h], [0, h - int(h * 0.1), w, h]):
                    d.rectangle(box, fill=(*col, 200))
            elif cat == "midground":
                d.rectangle([0, int(h * 0.66), w, h], fill=(*col, 200))
            elif cat in ("character", "expression", "pose"):
                d.rounded_rectangle([w * 0.2, h * 0.18, w * 0.8, h * 0.98], radius=int(w * 0.12), fill=(*col, 235), outline=(255, 255, 255, 255), width=6)
                d.ellipse([w * 0.3, h * 0.02, w * 0.7, h * 0.32], fill=(*col, 245), outline=(255, 255, 255, 255), width=6)
            else:
                d.rounded_rectangle([w * 0.08, h * 0.08, w * 0.92, h * 0.92], radius=int(w * 0.08), fill=(*col, 220), outline=(255, 255, 255, 255), width=5)
        else:
            for i in range(0, h, max(8, h // 24)):
                shade = tuple(max(0, min(255, c + (i * 60 // h) - 30)) for c in col)
                d.rectangle([0, i, w, i + h // 24 + 1], fill=(*shade, 255))
        label = a["asset_id"]
        size = max(14, int(min(w, h) * 0.06))
        font = ImageFont.truetype(font_path, size) if font_path else ImageFont.load_default()
        words = label.split("_")
        lines = ["_".join(words[:2]), "_".join(words[2:])] if len(words) > 2 else [label]
        y = h * (0.905 if cat == "foreground" else 0.72 if cat == "midground" else 0.45)
        for line in lines:
            if not line:
                continue
            tw = d.textlength(line, font=font)
            d.text(((w - tw) / 2, y), line, font=font, fill=(255, 255, 255, 255), stroke_width=max(2, size // 10), stroke_fill=(0, 0, 0, 255))
            y += size * 1.2
        f.parent.mkdir(parents=True, exist_ok=True)
        im.save(f)
        a["status"] = "placeholder"
        made += 1
    save_json(args.manifest, man)
    ok(f"{made} placeholder(s) created. They are NOT final art — replace them before the final render.")


GEN_SUFFIX = {
    "midjourney": lambda a, ar: f" --ar {ar} --style raw" + (f" --no {a['negative']}" if a.get("negative") else ""),
    "generic": lambda a, ar: "",
    "sdxl": lambda a, ar: "",
    "flux": lambda a, ar: "",
    "dalle": lambda a, ar: "",
    "ideogram": lambda a, ar: "",
    "chatgpt": lambda a, ar: "",   # manual ChatGPT image generation (handled in build_chatgpt_prompt)
    "openai": lambda a, ar: "",    # OpenAI Images API (cf_openai_images.py)
}


def orientation(ar: str) -> str:
    try:
        w, h = (float(x) for x in ar.split(":"))
    except ValueError:
        return "square"
    r = w / h
    return "portrait" if r < 0.95 else "landscape" if r > 1.05 else "square"


def reference_file(man: dict, a: dict) -> str | None:
    """File of the approved/available reference sheet of the asset's character (None for the sheet itself)."""
    if a.get("category") == "reference_sheet" or not a.get("character_ref"):
        return None
    char = next((c for c in man.get("characters", []) if c["id"] == a["character_ref"]), None)
    if not char or not char.get("reference_asset"):
        return None
    ref = next((x for x in man.get("assets", []) if x["asset_id"] == char["reference_asset"]), None)
    return (ref.get("file") or default_file(ref)) if ref else None


def build_chatgpt_prompt(man: dict, a: dict) -> dict:
    """Natural-language prompt for manual use in the ChatGPT app (one image per message)."""
    cm = config("image_generators")["chatgpt_manual"]
    chars = {c["id"]: c for c in man.get("characters", [])}
    ar = a.get("aspect_ratio") or man.get("defaults", {}).get("aspect_ratio", "1:1")
    transparent = a.get("transparent", a["category"] in TRANSPARENT_CATEGORIES)
    lines = ["Create one image.", "", "Subject: " + a["prompt"].strip().rstrip(".") + "."]
    char = chars.get(a.get("character_ref") or "")
    if char and char["master_prompt"][:40] not in a["prompt"]:
        lines.append("Character identity: " + char["master_prompt"].strip().rstrip(".") + ".")
    if man.get("style_anchor"):
        lines.append("Art style: " + man["style_anchor"].strip().rstrip(".") + ".")
    cam = "; ".join(a[k] for k in ("camera_angle", "composition", "lighting") if a.get(k))
    if cam:
        lines.append("Camera & lighting: " + cam + ".")
    ref = reference_file(man, a)
    if ref and char:
        lines.append(cm["reference_instruction"].format(file=Path(ref).name, name=char.get("name", char["id"])))
    lines.append(cm["orientations"][orientation(ar)] + (f" — final use {ar}; keep important elements in the centre." if ar not in ("1:1", "2:3", "3:2") else "."))
    if transparent:
        lines.append("Full body completely inside the frame with generous margin on every side; nothing cropped. " + cm["transparent_instruction"])
    elif a.get("background_requirements"):
        lines.append("Background: " + a["background_requirements"].rstrip(".") + ".")
    lines.append(cm["no_text_instruction"])
    negative = ", ".join(x for x in [a.get("negative_prompt", ""), man.get("global_negative", "")] if x).strip(", ")
    if negative:
        lines.append("Avoid: " + negative + ".")
    return {"asset_id": a["asset_id"], "file": a.get("file", default_file(a)), "category": a["category"], "aspect_ratio": ar,
            "resolution": a.get("resolution", ""), "transparent": transparent, "seed": a.get("seed"), "negative": "",
            "reference_file": ref or "", "chatgpt_orientation": orientation(ar), "prompt": "\n".join(lines)}


def build_prompt(man: dict, a: dict, generator: str) -> dict:
    if generator == "chatgpt":
        return build_chatgpt_prompt(man, a)
    chars = {c["id"]: c for c in man.get("characters", [])}
    parts = [a["prompt"].strip()]
    if a.get("character_ref") in chars and chars[a["character_ref"]]["master_prompt"][:40] not in a["prompt"]:
        parts.append(chars[a["character_ref"]]["master_prompt"].strip())
    if man.get("style_anchor") and man["style_anchor"][:30] not in a["prompt"]:
        parts.append(man["style_anchor"].strip())
    for key in ("camera_angle", "composition", "lighting"):
        if a.get(key):
            parts.append(a[key])
    transparent = a.get("transparent", a["category"] in TRANSPARENT_CATEGORIES)
    if transparent:
        parts.append("isolated subject, full body fully inside frame, nothing cropped, plain transparent background (or flat solid #00FF00 background if transparency is unsupported), no ground shadow")
    elif a.get("background_requirements"):
        parts.append(a["background_requirements"])
    negative = ", ".join(x for x in [a.get("negative_prompt", ""), man.get("global_negative", "")] if x).strip(", ")
    ar = a.get("aspect_ratio") or man.get("defaults", {}).get("aspect_ratio", "1:1")
    prompt = ", ".join(p.rstrip(". ") for p in parts if p)
    entry = {"asset_id": a["asset_id"], "file": a.get("file", default_file(a)), "category": a["category"], "aspect_ratio": ar,
             "resolution": a.get("resolution", ""), "transparent": transparent, "seed": a.get("seed"), "negative": negative}
    if generator in ("dalle", "ideogram", "openai") and negative:
        prompt += f". Avoid: {negative}"
        entry["negative"] = ""
    entry["prompt"] = prompt + GEN_SUFFIX.get(generator, GEN_SUFFIX["generic"])(entry, ar)
    return entry


def cmd_prompts(args) -> None:
    man = load_json(args.manifest)
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)
    entries = [build_prompt(man, a, args.generator) for a in man.get("assets", []) if a.get("prompt", "TODO") != "TODO"]
    order = ["reference_sheet", "character", "expression", "pose", "background", "midground", "foreground", "prop", "diagram",
             "vfx", "atmosphere", "text_overlay", "thumbnail", "branding"]
    entries.sort(key=lambda e: (order.index(e["category"]) if e["category"] in order else 99, e["asset_id"]))
    save_json(out / f"prompts_{args.generator}.json", entries)
    with (out / f"prompts_{args.generator}.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["asset_id", "file", "category", "aspect_ratio", "resolution", "transparent", "seed", "prompt", "negative"],
                           extrasaction="ignore")
        w.writeheader()
        for e in entries:
            w.writerow(e)
    lines = [f"# Image prompts — {args.generator}", "",
             "Urutan kerja: buat reference sheet karakter dulu → setujui → gunakan sebagai referensi (image-to-image / character reference) untuk semua pose & ekspresi.",
             "Simpan setiap hasil dengan nama file persis seperti kolom *file*.", ""]
    if args.generator == "chatgpt":
        cm = config("image_generators")["chatgpt_manual"]
        starter = ("I will ask you for a series of images for one video project. Keep ONE consistent art style for all of them: "
                   + (man.get("style_anchor", "").strip().rstrip(".") or "the style I describe") + ". "
                   "Rules for every image: one image per message; no text, letters or watermark in the image; "
                   "when I attach a character reference image, keep that character identical (face, colours, markings, proportions); "
                   "when I ask for a transparent background, give a real transparent PNG, or a flat solid pure green (#00FF00) "
                   "background if transparency is not possible — never a drawn checkerboard. Reply 'OK' and wait for my first request.")
        write_text(out / "chatgpt_session_starter.txt", starter + "\n")
        lines += ["## Cara memakai di ChatGPT (manual)", "",
                  "1. Buka **satu** percakapan baru di ChatGPT khusus proyek ini; tempel isi `chatgpt_session_starter.txt` sebagai pesan pertama.",
                  "2. Kerjakan berurutan dari atas: **reference sheet dulu**, tunjukkan hasilnya ke Claude untuk disetujui.",
                  "3. Untuk aset karakter: lampirkan file reference sheet yang disebut di prompt, lalu tempel prompt-nya.",
                  "4. Satu gambar per pesan. Unduh PNG, lalu unggah ke Claude sambil menyebut Asset ID (Claude menamai & memeriksa file).",
                  "5. Hasil berlatar hijau/putih polos → Claude menghapus latarnya (`cf_assets.py cutout`). Pola kotak-kotak palsu → minta ulang dengan latar hijau polos.",
                  "6. Karakter berubah? Minta ChatGPT *mengedit* gambar yang sudah benar daripada membuat baru.", ""]
        lines += [f"- {n}" for n in cm["notes"]] + [""]
    cur = None
    for e in entries:
        if e["category"] != cur:
            cur = e["category"]
            lines += [f"## {cur}", ""]
        lines += [f"### {e['asset_id']}", f"- File: `{e['file']}` · AR {e['aspect_ratio']} · {e['resolution'] or 'res bebas'} · transparan: {'ya' if e['transparent'] else 'tidak'}"]
        if e.get("reference_file"):
            lines.append(f"- Lampirkan referensi: `{e['reference_file']}`")
        if e.get("chatgpt_orientation"):
            lines.append(f"- Pilih rasio di ChatGPT: **{e['chatgpt_orientation']}**")
        lines += ["", "```text", e["prompt"], "```"]
        if e.get("negative"):
            lines += ["Negative prompt:", "```text", e["negative"], "```"]
        lines.append("")
    write_text(out / f"prompts_{args.generator}.md", "\n".join(lines))
    ok(f"{len(entries)} prompt(s) → {out}/prompts_{args.generator}.(md|csv|json)")
    skipped = [a["asset_id"] for a in man.get("assets", []) if a.get("prompt", "TODO") == "TODO"]
    if skipped:
        warn(f"Skipped (no prompt yet): {', '.join(skipped)}")


def cmd_link(args) -> None:
    man = load_json(args.manifest)
    root = Path(args.root)
    a = next((x for x in man.get("assets", []) if x["asset_id"] == args.asset_id), None)
    if not a:
        fail(f"{args.asset_id} not in manifest")
    src = Path(args.file)
    if not src.exists():
        fail(f"File not found: {src}")
    dest = root / a.setdefault("file", default_file(a))
    if src.suffix.lower() != dest.suffix.lower():
        dest = dest.with_suffix(src.suffix.lower())
        a["file"] = str(dest.relative_to(root))
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.resolve() != dest.resolve():
        shutil.copy2(src, dest)
    a["status"] = args.status
    if args.source:
        a["source"] = args.source
    save_json(args.manifest, man)
    ok(f"{args.asset_id} → {dest} ({args.status})")


def cmd_cutout(args) -> None:
    cutout_image(args.file, args.out, color=args.color, tolerance=args.tolerance, softness=args.softness, mode=args.mode,
                 feather=args.feather, trim=args.trim, despill=not args.no_despill)


def cutout_image(file, out, color="auto", tolerance=48, softness=36, mode="auto", feather=1.0, trim=None,
                 despill=True) -> Path:
    """Remove a flat background; returns the output path (always .png)."""
    from types import SimpleNamespace
    args = SimpleNamespace(file=file, out=out, color=color, tolerance=tolerance, softness=softness, mode=mode,
                           feather=feather, trim=trim, no_despill=not despill)
    if not pillow_available():
        fail("Pillow is required (pip install pillow).")
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    src = Path(args.file)
    if not src.exists():
        fail(f"File not found: {src}")
    im = Image.open(src).convert("RGBA")
    rgb = im.convert("RGB")
    w, h = rgb.size
    border = [rgb.getpixel((x, 0)) for x in range(0, w, max(1, w // 64))] + [rgb.getpixel((x, h - 1)) for x in range(0, w, max(1, w // 64))]
    border += [rgb.getpixel((0, y)) for y in range(0, h, max(1, h // 64))] + [rgb.getpixel((w - 1, y)) for y in range(0, h, max(1, h // 64))]
    if args.color and args.color != "auto":
        from cf_common import hex_to_rgb
        key = hex_to_rgb(args.color)
    else:
        key = tuple(sorted(c[i] for c in border)[len(border) // 2] for i in range(3))
    spread = max(max(abs(c[i] - key[i]) for i in range(3)) for c in border)
    greenish = key[1] > 120 and key[1] > key[0] + 60 and key[1] > key[2] + 60
    mode = args.mode if args.mode != "auto" else ("global" if greenish else "flood")
    # Chebyshev colour distance to the key colour (C-level ops)
    diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, key))
    r, g, b = diff.split()
    dist = ImageChops.lighter(ImageChops.lighter(r, g), b)
    tol, soft = int(args.tolerance), max(1, int(args.softness))
    if mode == "flood":
        cand = dist.point(lambda v: 255 if v <= tol + soft else 0)
        step = 1 if (w + h) < 6000 else 2
        seeds = [(x, 0) for x in range(0, w, step)] + [(x, h - 1) for x in range(0, w, step)] + \
                [(0, y) for y in range(0, h, step)] + [(w - 1, y) for y in range(0, h, step)]
        for xy in seeds:
            if cand.getpixel(xy) == 255:
                ImageDraw.floodfill(cand, xy, 128)
        region = cand.point(lambda v: 255 if v == 128 else 0)          # background connected to the border
        ramp = dist.point(lambda v: 0 if v <= tol else 255 if v >= tol + soft else int((v - tol) * 255 / soft))
        alpha = ImageChops.lighter(ImageChops.invert(region), ramp)
    else:
        alpha = dist.point(lambda v: 0 if v <= tol else 255 if v >= tol + soft else int((v - tol) * 255 / soft))
    if args.feather and args.feather > 0:
        alpha = ImageChops.darker(alpha, alpha.filter(ImageFilter.GaussianBlur(args.feather)).point(lambda v: min(255, int(v * 1.15))))
    alpha = ImageChops.darker(alpha, im.getchannel("A"))
    out = im.copy()
    if greenish and not args.no_despill:
        rr, gg, bb, _ = out.split()
        gg = ImageChops.darker(gg, ImageChops.lighter(rr, bb))
        out = Image.merge("RGBA", (rr, gg, bb, alpha))
    else:
        out.putalpha(alpha)
    bbox = alpha.point(lambda v: 255 if v > 20 else 0).getbbox()
    if not bbox:
        fail("Everything was keyed out — lower --tolerance or pass --color.")
    if args.trim is not None and args.trim >= 0:
        pad = int(args.trim)
        out = out.crop((max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(w, bbox[2] + pad), min(h, bbox[3] + pad)))
    dest = Path(args.out)
    if dest.suffix.lower() != ".png":
        dest = dest.with_suffix(".png")
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.save(dest)
    removed = 100 - 100 * alpha.point(lambda v: 255 if v > 20 else 0).histogram()[255] / (w * h)
    ok(f"{dest} ({out.size[0]}x{out.size[1]}, key {'#%02X%02X%02X' % key}, mode {mode}, ~{removed:.0f}% background removed)")
    if spread > 90 and args.color in (None, "", "auto"):
        warn("Border colour is not uniform — the background may not be flat. Check the result; consider --color or a real matting tool.")
    edge = bbox[0] == 0 or bbox[1] == 0 or bbox[2] == w or bbox[3] == h
    if edge:
        warn("Subject touches the image edge — it may be cut off. Regenerate with more margin if limbs are cropped.")
    print("Periksa hasilnya secara visual (tepi rambut/bulu, area berwarna mirip latar). Untuk hasil profesional gunakan tool matting/remove-background khusus.")
    return dest


def cmd_set_status(args) -> None:
    man = load_json(args.manifest)
    ids = [x.strip() for x in args.asset_ids.split(",") if x.strip()]
    found = 0
    for a in man.get("assets", []):
        if a["asset_id"] in ids:
            a["status"] = args.status
            if args.note:
                a["notes"] = (a.get("notes", "") + " " + args.note).strip()
            found += 1
    missing = set(ids) - {a["asset_id"] for a in man.get("assets", [])}
    if missing:
        warn(f"Not in manifest: {', '.join(sorted(missing))}")
    save_json(args.manifest, man)
    ok(f"{found} asset(s) → {args.status}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("sync"); p.add_argument("manifest"); p.add_argument("storyboard"); p.add_argument("--reset-scenes", action="store_true"); p.set_defaults(func=cmd_sync)
    p = sub.add_parser("check"); p.add_argument("manifest"); p.add_argument("--root", default="."); p.add_argument("--strict", action="store_true"); p.set_defaults(func=cmd_check)
    p = sub.add_parser("placeholders"); p.add_argument("manifest"); p.add_argument("--root", default="."); p.add_argument("--only-missing", action="store_true"); p.set_defaults(func=cmd_placeholders)
    p = sub.add_parser("prompts"); p.add_argument("manifest"); p.add_argument("--generator", default="generic", choices=list(GEN_SUFFIX)); p.add_argument("--outdir", required=True); p.set_defaults(func=cmd_prompts)
    p = sub.add_parser("link"); p.add_argument("manifest"); p.add_argument("asset_id"); p.add_argument("file"); p.add_argument("--root", default=".")
    p.add_argument("--status", default="uploaded", choices=["generated", "uploaded", "approved"]); p.add_argument("--source"); p.set_defaults(func=cmd_link)
    p = sub.add_parser("set-status"); p.add_argument("manifest"); p.add_argument("asset_ids", help="comma-separated")
    p.add_argument("status", choices=["planned", "prompted", "generated", "uploaded", "placeholder", "approved", "rejected"])
    p.add_argument("--note"); p.set_defaults(func=cmd_set_status)
    p = sub.add_parser("cutout"); p.add_argument("file"); p.add_argument("--out", required=True); p.add_argument("--color", default="auto")
    p.add_argument("--tolerance", type=int, default=48); p.add_argument("--softness", type=int, default=36)
    p.add_argument("--mode", default="auto", choices=["auto", "flood", "global"]); p.add_argument("--feather", type=float, default=1.0)
    p.add_argument("--trim", type=int, default=None, help="crop to subject + N px padding"); p.add_argument("--no-despill", action="store_true")
    p.set_defaults(func=cmd_cutout)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
