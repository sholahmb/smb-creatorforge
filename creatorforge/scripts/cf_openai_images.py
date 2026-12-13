#!/usr/bin/env python3
"""Optional OpenAI Images API client for visual assets (Stage 8-9). Paid calls require --yes.

Generates the assets of asset_manifest.json automatically with an OpenAI GPT Image
model. Without --yes, `generate` only prints a dry-run plan (assets, sizes, quality,
reference images, estimated USD) and does not contact the API. The skill must show
that plan to the user and get explicit approval before re-running with --yes.

Authentication: environment variable OPENAI_API_KEY (or --key-file PATH). The key
is never printed or written anywhere. A ChatGPT subscription is NOT an API key:
API usage is billed separately on platform.openai.com.

Subcommands
  models     List image-capable models on the account (free).        GET  /v1/models
  generate   Generate manifest assets (PAID with --yes).              POST /v1/images/generations
             Character assets whose character has a reference sheet   POST /v1/images/edits
             file are generated FROM that reference (consistency).
  one        Generate a single image from a prompt (PAID with --yes).

Selection (generate): --assets ID,ID | --category reference_sheet,character | --missing (default:
only assets without a usable file) | --force (regenerate even if a file exists).

Typical flow
  cf_openai_images.py models
  cf_openai_images.py generate 05_visual/asset_manifest.json --root P --category reference_sheet           # dry run
  cf_openai_images.py generate 05_visual/asset_manifest.json --root P --category reference_sheet --yes     # after approval
  cf_assets.py set-status 05_visual/asset_manifest.json REF_KANCIL_001_SHEET approved                      # user approved the sheet
  cf_openai_images.py generate 05_visual/asset_manifest.json --root P --missing                            # dry run for the rest
  cf_openai_images.py generate 05_visual/asset_manifest.json --root P --missing --yes

Transparent assets: requested with background=transparent when the model supports it;
otherwise (or if the API rejects it) the prompt asks for a flat #00FF00 background and
the result is keyed out automatically (cf_assets.cutout_image). Results get status
"generated" and source "openai:<model>"; the user still reviews and approves them.
Model names, sizes and prices change: see config/image_generators.json and verify with
`models` and the official docs before relying on them.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cf_common import config, fail, info, load_json, ok, save_json, warn  # noqa: E402
import cf_assets  # noqa: E402

CFG = config("image_generators")["openai"]


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

def api_key(args) -> str:
    if getattr(args, "key_file", None):
        return Path(args.key_file).read_text(encoding="utf-8").strip()
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        fail("OPENAI_API_KEY is not set. Ask the user to set it as an environment variable or key file "
             "(never paste keys in chat), or use the manual ChatGPT prompts: cf_assets.py prompts --generator chatgpt.")
    return key


def request(args, method: str, path: str, body: dict | None = None, multipart: tuple[bytes, str] | None = None) -> dict:
    url = f"{args.base_url.rstrip('/')}{path}"
    headers = {"Authorization": f"Bearer {api_key(args)}", "Accept": "application/json"}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif multipart is not None:
        data, ctype = multipart
        headers["Content-Type"] = ctype
    last = ""
    for attempt in range(4):
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=args.timeout) as resp:
                return json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as exc:
            last = exc.read().decode("utf-8", errors="replace")[:1500]
            if exc.code in (429, 500, 502, 503, 504) and attempt < 3:
                wait = 2 ** attempt * 3
                warn(f"OpenAI API {exc.code}; retry in {wait}s")
                time.sleep(wait)
                continue
            raise ApiError(exc.code, last)
        except urllib.error.URLError as exc:
            fail(f"Network error contacting OpenAI ({exc.reason}). The host may be blocked in this environment.")
    raise ApiError(0, last)


class ApiError(Exception):
    def __init__(self, code: int, detail: str):
        super().__init__(f"OpenAI API {code}: {detail}")
        self.code, self.detail = code, detail


def encode_multipart(fields: dict, files: list[tuple[str, Path]]) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    out = []
    for k, v in fields.items():
        if v is None:
            continue
        out.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode("utf-8"))
    for name, path in files:
        ctype = "image/png" if path.suffix.lower() == ".png" else "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/webp"
        out.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"; filename=\"{path.name}\"\r\n"
                    f"Content-Type: {ctype}\r\n\r\n").encode("utf-8") + path.read_bytes() + b"\r\n")
    out.append(f"--{boundary}--\r\n".encode())
    return b"".join(out), f"multipart/form-data; boundary={boundary}"


# ---------------------------------------------------------------------------
# Planning helpers
# ---------------------------------------------------------------------------

def model_meta(model: str) -> dict:
    return CFG["models"].get(model, CFG["unknown_model_defaults"])


def pick_size(meta: dict, aspect: str, resolution: str | None) -> str:
    try:
        aw, ah = (float(x) for x in aspect.split(":"))
    except ValueError:
        aw, ah = 1.0, 1.0
    ratio = aw / ah
    if meta.get("size_mode") == "custom":
        mult = int(meta.get("size_multiple", 16))
        max_edge = int(meta.get("max_long_edge", 2048))
        max_ratio = float(meta.get("max_ratio", 3.0))
        ratio = min(max(ratio, 1 / max_ratio), max_ratio)
        if resolution:
            tw, th = (int(x) for x in resolution.split("x"))
            long_edge = min(max(tw, th), max_edge)
        else:
            long_edge = min(1536, max_edge)
        w, h = (long_edge, long_edge / ratio) if ratio >= 1 else (long_edge * ratio, long_edge)
        w, h = max(mult, int(round(w / mult)) * mult), max(mult, int(round(h / mult)) * mult)
        return f"{w}x{h}"
    sizes = meta.get("sizes", ["1024x1024"])
    best = min(sizes, key=lambda s: abs((int(s.split("x")[0]) / int(s.split("x")[1])) - ratio))
    return best


def est_cost(meta: dict, size: str, quality: str) -> float:
    w, h = (int(x) for x in size.split("x"))
    base = float(meta.get("usd_per_image_1024", {}).get(quality, meta.get("usd_per_image_1024", {}).get("medium", 0.06)))
    return base * max(1.0, (w * h) / (1024 * 1024))


def select_assets(man: dict, root: Path, args) -> list[dict]:
    ids = {x.strip() for x in (args.assets or "").split(",") if x.strip()}
    cats = {x.strip() for x in (args.category or "").split(",") if x.strip()}
    chosen = []
    for a in man.get("assets", []):
        if ids and a["asset_id"] not in ids:
            continue
        if cats and a["category"] not in cats:
            continue
        if a.get("prompt", "TODO").strip() in ("", "TODO"):
            continue
        if a["category"] in ("text_overlay",):
            continue
        f = root / a.get("file", cf_assets.default_file(a))
        usable = f.exists() and a.get("status") not in (None, "planned", "prompted", "placeholder", "rejected")
        if usable and not args.force and not ids:
            continue
        chosen.append(a)
    order = ["reference_sheet", "character", "expression", "pose", "background", "midground", "foreground", "prop",
             "diagram", "vfx", "atmosphere", "thumbnail", "branding"]
    chosen.sort(key=lambda a: (order.index(a["category"]) if a["category"] in order else 99, a["asset_id"]))
    return chosen


def plan(man: dict, root: Path, args) -> list[dict]:
    meta = model_meta(args.model)
    items = []
    for a in select_assets(man, root, args):
        ar = a.get("aspect_ratio") or man.get("defaults", {}).get("aspect_ratio", "1:1")
        transparent = a.get("transparent", a["category"] in cf_assets.TRANSPARENT_CATEGORIES)
        entry = cf_assets.build_prompt(man, a, "openai")
        ref_rel = cf_assets.reference_file(man, a)
        ref_path = (root / ref_rel) if ref_rel else None
        ref_asset = None
        if ref_rel:
            char = next(c for c in man["characters"] if c["id"] == a["character_ref"])
            ref_asset = next((x for x in man["assets"] if x["asset_id"] == char["reference_asset"]), None)
        use_ref = bool(ref_path and ref_path.exists() and not args.no_reference and meta.get("reference_images", True))
        ref_note, blocked = "", ""
        if ref_rel and not use_ref:
            ref_note = "reference sheet file missing" if not (ref_path and ref_path.exists()) else "reference disabled"
            if not args.no_reference and not (ref_path and ref_path.exists()):
                blocked = f"generate & approve {ref_asset['asset_id'] if ref_asset else 'the reference sheet'} first (or pass --no-reference)"
        elif use_ref and ref_asset and ref_asset.get("status") != "approved":
            ref_note = f"reference {ref_asset['asset_id']} not approved yet"
            if not args.allow_unapproved_ref:
                blocked = f"{ref_asset['asset_id']} is not approved (cf_assets.py set-status ... approved after the user reviews it)"
        native_t = transparent and meta.get("transparent_background", False) and not args.green_screen
        prompt = entry["prompt"]
        if transparent and not native_t:
            prompt += (", isolated on a perfectly flat solid pure green #00FF00 background, no shadow, no floor, "
                       "no green on the subject")
        if use_ref:
            prompt = ("Use the attached reference image as the exact identity of the character (same face, colours, markings, "
                      "proportions and art style). " + prompt)
        size = pick_size(meta, ar, a.get("resolution"))
        items.append({"asset_id": a["asset_id"], "category": a["category"], "file": a.get("file", cf_assets.default_file(a)),
                      "size": size, "quality": args.quality, "transparent": transparent,
                      "background": "transparent" if native_t else ("opaque" if transparent else "auto"),
                      "key_out_green": transparent and not native_t, "reference": str(ref_rel) if use_ref else "",
                      "reference_note": ref_note, "blocked": blocked, "prompt": prompt,
                      "est_usd": round(est_cost(meta, size, args.quality) * args.n, 3)})
    return items


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_models(args) -> None:
    data = request(args, "GET", "/v1/models")
    ids = sorted(m.get("id", "") for m in data.get("data", []))
    image = [i for i in ids if "image" in i or i.startswith("dall-e")]
    for i in image:
        meta = CFG["models"].get(i)
        print(f"- {i}" + (f"  [config: {meta['status']}]" if meta else "  [not in config: sizes/prices unknown]"))
    if not image:
        warn("No image models found on this account/key.")
    if args.out:
        save_json(args.out, {"image_models": image, "all_models": ids})


def save_image(item: dict, resp: dict, root: Path) -> Path:
    d = (resp.get("data") or [{}])[0]
    if d.get("b64_json"):
        raw = base64.b64decode(d["b64_json"])
    elif d.get("url"):
        with urllib.request.urlopen(d["url"], timeout=120) as r:
            raw = r.read()
    else:
        raise ApiError(0, f"unexpected response keys {list(resp)}")
    dest = root / item["file"]
    dest = dest.with_suffix(".png")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if item["key_out_green"]:
        tmp = dest.with_name(dest.stem + "_raw.png")
        tmp.write_bytes(raw)
        cf_assets.cutout_image(tmp, dest, color="#00FF00", trim=None)
    else:
        dest.write_bytes(raw)
    return dest


def generate_one(args, item: dict, root: Path) -> dict:
    meta = model_meta(args.model)
    fields = {"model": args.model, "prompt": item["prompt"], "size": item["size"], "quality": item["quality"], "n": 1}
    if item["background"] != "auto":
        fields["background"] = item["background"]
    if item["background"] == "transparent":
        fields["output_format"] = "png"
    if args.input_fidelity and meta.get("input_fidelity") and item["reference"]:
        fields["input_fidelity"] = args.input_fidelity
    if item["reference"]:
        body = encode_multipart({k: str(v) for k, v in fields.items()}, [("image[]", root / item["reference"])])
        return request(args, "POST", "/v1/images/edits", multipart=body)
    return request(args, "POST", "/v1/images/generations", body=fields)


def cmd_generate(args) -> None:
    man = load_json(args.manifest)
    root = Path(args.root)
    allitems = plan(man, root, args)
    blocked = [i for i in allitems if i["blocked"]]
    items = [i for i in allitems if not i["blocked"]]
    for b in blocked:
        warn(f"skip {b['asset_id']}: {b['blocked']}")
    if not items:
        ok("Nothing to generate now (use --assets/--category/--force to choose assets).")
        return
    meta = model_meta(args.model)
    total = round(sum(i["est_usd"] for i in items), 2)
    if len(items) > args.max_images:
        fail(f"{len(items)} images selected > --max-images {args.max_images}. Narrow the selection or raise the cap after user approval.")
    if not args.yes:
        print(json.dumps({"dry_run": True, "action": "openai_image_generation", "model": args.model,
                          "model_status": meta.get("status"), "images": len(items), "estimated_usd_total": total,
                          "price_note": "Rough estimate from config/image_generators.json; real billing is per token and changes — check the OpenAI pricing page.",
                          "items": [{k: i[k] for k in ("asset_id", "size", "quality", "background", "key_out_green", "reference", "reference_note", "est_usd")} for i in items],
                          "skipped_until_reference_ready": [b["asset_id"] for b in blocked],
                          "next_step": "Show this plan to the user. Re-run with --yes only after explicit approval of the cost."},
                         ensure_ascii=False, indent=2))
        return
    by_id = {a["asset_id"]: a for a in man["assets"]}
    done, failed = 0, []
    for it in items:
        info(f"→ {it['asset_id']} ({it['size']}, {it['quality']}{', ref' if it['reference'] else ''}{', transparent' if it['transparent'] else ''})")
        try:
            try:
                resp = generate_one(args, it, root)
            except ApiError as e:
                if it["background"] == "transparent" and e.code == 400 and "background" in e.detail.lower():
                    warn("Transparent background rejected by the model → retrying with green screen + cutout.")
                    it["background"], it["key_out_green"] = "opaque", True
                    it["prompt"] += ", isolated on a perfectly flat solid pure green #00FF00 background, no shadow, no floor"
                    resp = generate_one(args, it, root)
                else:
                    raise
            dest = save_image(it, resp, root)
        except ApiError as e:
            warn(str(e))
            failed.append(it["asset_id"])
            if e.code in (401, 403):
                break
            continue
        a = by_id[it["asset_id"]]
        a["file"] = str(dest.relative_to(root)) if dest.is_relative_to(root) else str(dest)
        a["status"] = "generated"
        a["source"] = f"openai:{args.model}" + (f" (ref {Path(it['reference']).stem})" if it["reference"] else "")
        save_json(args.manifest, man)  # save after each image so partial runs are kept
        done += 1
        ok(f"{it['asset_id']} → {dest}")
    ok(f"{done}/{len(items)} image(s) generated with {args.model} (estimated ≈ ${total}).")
    if failed:
        warn(f"Failed: {', '.join(failed)}")
    print("Next: cf_assets.py check (transparency, cut-off, resolution) and show the images to the user for approval "
          "(cf_assets.py set-status ... approved). Generated ≠ approved.")


def cmd_one(args) -> None:
    meta = model_meta(args.model)
    size = args.size or pick_size(meta, args.aspect, None)
    est = round(est_cost(meta, size, args.quality), 3)
    if not args.yes:
        print(json.dumps({"dry_run": True, "model": args.model, "size": size, "quality": args.quality, "estimated_usd": est,
                          "next_step": "Re-run with --yes after the user approves."}, indent=2))
        return
    item = {"prompt": args.prompt, "size": size, "quality": args.quality, "reference": args.reference or "",
            "background": "transparent" if args.transparent else "auto", "key_out_green": False, "file": args.out}
    resp = generate_one(args, item, Path("."))
    ok(f"→ {save_image(item, resp, Path('.'))}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", CFG["base_url"]))
    ap.add_argument("--key-file")
    ap.add_argument("--timeout", type=int, default=300)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("models"); p.add_argument("--out"); p.set_defaults(func=cmd_models)
    p = sub.add_parser("generate")
    p.add_argument("manifest"); p.add_argument("--root", default=".")
    p.add_argument("--model", default=CFG["default_model"]); p.add_argument("--quality", default=CFG["default_quality"],
                                                                            choices=["low", "medium", "high", "auto"])
    p.add_argument("--assets"); p.add_argument("--category"); p.add_argument("--missing", action="store_true",
                                                                             help="default behaviour; kept for readability")
    p.add_argument("--force", action="store_true"); p.add_argument("--no-reference", action="store_true")
    p.add_argument("--allow-unapproved-ref", action="store_true", help="use reference sheets that the user has not approved yet")
    p.add_argument("--green-screen", action="store_true", help="never use native transparency; key out green instead")
    p.add_argument("--input-fidelity", choices=["low", "high"]); p.add_argument("--n", type=int, default=1, help=argparse.SUPPRESS)
    p.add_argument("--max-images", type=int, default=CFG["max_images_per_run"])
    p.add_argument("--yes", action="store_true", help="user approved the paid call"); p.set_defaults(func=cmd_generate)
    p = sub.add_parser("one")
    p.add_argument("--prompt", required=True); p.add_argument("--out", required=True)
    p.add_argument("--model", default=CFG["default_model"]); p.add_argument("--quality", default=CFG["default_quality"])
    p.add_argument("--aspect", default="1:1"); p.add_argument("--size"); p.add_argument("--reference")
    p.add_argument("--transparent", action="store_true"); p.add_argument("--input-fidelity", choices=["low", "high"])
    p.add_argument("--yes", action="store_true"); p.set_defaults(func=cmd_one)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
