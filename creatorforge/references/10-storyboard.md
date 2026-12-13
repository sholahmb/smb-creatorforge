# Stage 10 — Storyboard & Scene Design

`07_storyboard/storyboard.json` adalah **rencana render** sekaligus storyboard kreatif. Skema: `schemas/storyboard.schema.json`. Versi baca-manusia: `cf_storyboard.py md`. Shot list untuk editor: `cf_storyboard.py csv`.

## 1. Alur kerja

```
cf_storyboard.py skeleton 03_script/script_clean.md --aspect 9:16 --out 07_storyboard/storyboard.json [--per-scene 2]
# isi setiap scene (lihat §2–§4)
cf_assets.py sync 05_visual/asset_manifest.json 07_storyboard/storyboard.json   # aset baru → stub manifest
cf_storyboard.py estimate 07_storyboard/storyboard.json --lang id --style <gaya> [--target 60]
cf_storyboard.py md 07_storyboard/storyboard.json --out 07_storyboard/storyboard.md
cf_validate.py 07_storyboard/storyboard.json
```

Untuk dialog, pecah scene di pergantian pembicara bila visual berubah (siapa yang bicara biasanya yang di-framing). Isi `speaker` & `narration_tagged` (versi dengan audio tag) agar sinkronisasi dan subtitle tetap memakai `narration` bersih.

## 2. Ritme scene

- Short-form 9:16: perubahan visual setiap **1,5–4 detik** (scene baru, gerak kamera, layer masuk, teks, atau cut-in). Hook (0–3 detik) harus bergerak sejak frame pertama.
- Long-form 16:9: scene 4–10 detik boleh, tapi tetap ada perubahan visual kecil tiap 3–6 detik.
- Satu scene = satu ide visual. Jika narasi satu scene >~12 kata pada short-form, pertimbangkan dipecah.
- Waktu awal adalah **estimasi** (`timing_source: estimate`). Setelah voice-over final, Stage 12 mengganti start/end dari audio (`alignment`/`pauses`).

## 3. Field per scene

| Field storyboard (permintaan pengguna) | Kunci JSON | Contoh |
|---|---|---|
| Scene ID | `id` | `S03` (pola `S\d{2,3}[A-Z]?`; sisipan → `S03A`) |
| Narasi terkait | `narration` (+ `narration_tagged`, `speaker`) | "Buaya! Kamu tahu nggak?…" |
| Waktu mulai/selesai, durasi | `start`, `end`, `duration` | 6.2 / 10.4 / 4.2 |
| Tujuan scene | `purpose` (+ `beat`) | "Tipu daya dimulai" |
| Setting | `setting` | "Tepi sungai, pagi" |
| Background asset ID | layer `role: background` | `BG_RIVERBANK_001` |
| Character asset ID | layer `role: character` | `CHAR_KANCIL_003_MISCHIEVOUS` |
| Ekspresi & aksi karakter | `characters[] {id, expression, action}` | mischievous / berbicara ke sungai |
| Props | layer `role: prop` / `props[]` | `PROP_CUCUMBER_001` |
| Foreground | layer `role: foreground` / `foreground[]` | `FG_LEAVES_001` |
| Camera shot | `camera.shot` | extreme wide, wide, medium, close-up, extreme close-up, over-the-shoulder, top-down, low angle |
| Camera movement | `camera.move`, `camera.intensity`, `camera.focus` | `push_in`, 0.08, {x:0.4,y:0.6} |
| Character movement | layer `enter/exit/idle/drift` + `character_movement` (teks) | slide_right masuk, idle talk |
| Environmental movement | layer MG/FG/ATM `drift` + `environment_motion` | daun bergeser, gelombang |
| Animasi masuk/keluar | layer `enter`, `exit` | `{type: pop, duration: 0.35, delay: 0.2}` |
| Transisi | `transition_in` | `{type: fade, duration: 0.3}` (transisi **menuju** scene ini) |
| On-screen text | `on_screen_text` | `{text, style: title|label|highlight|caption, position: top|upper|center|lower|bottom, at, until}` |
| Subtitle | `subtitle` (opsional; default dari words.json) | — |
| Sound effects | `sfx[] {file, at, gain_db, description}` | splash di 0.0 s |
| Background music direction | `audio.music_direction` (global) + `music_cue` per scene | "groove jenaka masuk" |
| Catatan | `notes` | — |

Semua waktu di dalam scene (layer `start/end`, `enter.delay`, `sfx.at`, teks `at/until`) **relatif terhadap awal scene**. `enter.delay` ditambahkan ke `start` layer.

## 4. Layer & posisi (renderer)

```json
{"asset_id": "CHAR_KANCIL_003_MISCHIEVOUS", "role": "character",
 "position": {"x": 0.38, "y": 0.92, "anchor": "bottom"}, "scale": 0.42,
 "enter": {"type": "slide_right", "duration": 0.45, "delay": 0.1},
 "exit": {"type": "fade", "duration": 0.3},
 "idle": "talk", "flip": false, "start": 0.0, "end": 3.8}
```
- Koordinat = pecahan kanvas (0–1). `anchor: bottom` → `y` = posisi kaki.
- `scale` karakter = tinggi sebagai pecahan tinggi kanvas (0.35–0.55 untuk medium shot 9:16). Hormati skala relatif di Character Bible.
- Urutan layer = urutan tumpukan (pertama di bawah). Background selalu satu, lalu MG, karakter/props, FG, VFX, teks.
- `fit`: `cover` (penuh, default MG/FG/ATM), `height` (default karakter/props), `width`, `none`.
- Arah pandang: gunakan `flip: true` agar karakter menghadap lawan bicara.

## 5. Safe zone platform

Jangan menaruh teks penting/wajah di area UI platform (`config/platforms.json → platforms.<platform>.safe_zone`). Untuk 9:16 secara umum: hindari ±15% atas, ±20–25% bawah, dan ±12–15% kanan (ikon aksi). Teks layar → posisi `upper`/`center`; subtitle → area tengah-bawah di atas zona UI.

## 6. Gate persetujuan

Tampilkan storyboard (tabel ringkas: scene, waktu, narasi singkat, visual, kamera, transisi, teks, SFX) + opsi:
A. Setujui → produksi animatic · B. Ubah scene tertentu · C. Ubah ritme (lebih cepat/lambat) · Custom.
Simpan: `cf_project.py approve P storyboard`.
