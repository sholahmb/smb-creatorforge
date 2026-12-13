# Stage 13 — Automated Video Production Engine

## 1. Pilih jalur produksi (cek dulu yang tersedia)

| Jalur | Kapan | Syarat |
|---|---|---|
| **FFmpeg renderer bawaan** (`cf_render.py`) | default: 2.5D layer, kamera, transisi, teks, subtitle, musik, SFX | FFmpeg ≥4.3 (xfade), Pillow disarankan |
| **Remotion** | animasi lanjutan berbasis kode, template seri, kontrol per-frame | Node.js + Remotion; skill/plugin Remotion bila terpasang |
| **Editor manual** (CapCut, Premiere, DaVinci Resolve, After Effects) | pengguna ingin finishing manual atau animasi rig | ekspor paket: aset + storyboard.md + shotlist.csv + audio + SRT |
| **Video generation / connector** (image-to-video, platform video AI) | gerak organik pada aset tertentu (air, rambut, kamera 3D) | tool benar-benar tersedia **dan** persetujuan biaya; hasil dicek konsistensinya |

Jalankan `cf_render.py check` untuk melihat kemampuan FFmpeg (xfade, zoompan, subtitles/libass, sidechaincompress, loudnorm, libx264) dan font.

## 2. Animatic dulu

1. `cf_assets.py placeholders 05_visual/asset_manifest.json --root P --only-missing`
2. `cf_render.py render P --preview --out 08_video/animatic.mp4` (setengah resolusi, preset cepat)
3. `cf_render.py stills P --video 08_video/animatic.mp4` → `08_video/stills/contact_sheet.jpg` — **lihat gambarnya** untuk memeriksa komposisi, posisi karakter, teks, safe zone.
4. Tunjukkan animatic/contact sheet ke pengguna untuk cek timing sebelum aset final (hemat biaya generate).

## 3. Render final

```
cf_render.py render P --subtitles 09_subtitles/captions.ass --out 08_video/final.mp4
```
- Format dari storyboard (`format.width/height/fps`) atau `config/defaults.json → formats`.
- H.264 yuv420p, CRF 18, AAC 48 kHz stereo, `+faststart`; loudness −14 LUFS / −1,5 dBTP.
- Burn-in subtitle (ASS via libass; fallback overlay Pillow dari SRT). Untuk platform yang mendukung file caption, serahkan juga SRT/VTT terpisah (bisa render versi tanpa burn-in).
- Render ulang sebagian untuk debug: `--scenes S03,S04` (tanpa musik).
- Gagal render? Jalankan dengan `--keep-temp`, baca pesan FFmpeg, periksa path aset & nilai storyboard (`cf_validate.py`).

Verifikasi setelah render (jangan klaim selesai sebelum ini):
- `ffprobe` durasi ≈ durasi audio + tail; resolusi & fps sesuai.
- `cf_render.py stills` → lihat contact sheet.
- `cf_qa.py P`.

## 4. Remotion / editor / video AI

- **Remotion**: storyboard.json bisa dipetakan langsung — satu `<Sequence>` per scene (`from = start*fps`, `durationInFrames = duration*fps`), layer → `<Img>` dengan `interpolate()` untuk enter/exit/idle, audio → `<Audio>`, caption dari words.json. Jika skill Remotion tersedia, ikuti best practice-nya; jangan berasumsi terpasang.
- **Editor**: serahkan `07_storyboard/storyboard.md`, `shotlist.csv` (`cf_storyboard.py csv`), folder `06_assets/`, `04_audio/`, `09_subtitles/`. Penanda waktu scene dari storyboard (sudah disinkronkan audio).
- **Video generation** (image-to-video): hanya untuk shot tertentu yang benar-benar butuh gerak organik; tampilkan estimasi biaya & minta persetujuan; jaga identitas karakter (gunakan aset yang disetujui sebagai frame awal); hasil diperiksa konsistensinya; lalu masukkan sebagai layer/clip pengganti scene.

## 5. Multi-platform

Master 9:16 untuk Shorts/TikTok/Reels (lihat `config/platforms.json → multi_platform_strategy`). Versi 16:9 butuh storyboard terpisah (komposisi berbeda), bukan sekadar crop. Durasi: hormati batas tiap platform (`max_duration_s`).

## 6. Jujur tentang status

Bedakan di laporan: *animatic (placeholder)*, *preview (resolusi rendah)*, *final*. Jangan menyebut video "siap publish" bila masih ada placeholder, audio estimasi, atau FAIL di QA.
