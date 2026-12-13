# Changelog

## 1.1.0 — 2026-12-13

- **OpenAI Images API (otomatis)**: `scripts/cf_openai_images.py` — `models` (gratis), `generate` dari asset manifest dan `one`. Dry run dengan estimasi USD sebelum `--yes`; reference sheet dibuat & disetujui dulu lalu aset karakter dibuat dari sheet (endpoint edits); latar transparan native atau green-screen + cutout otomatis; ukuran dipilih per model (tetap 1024-an atau bebas kelipatan 16); retry 429/5xx; batas `--max-images`.
- **ChatGPT manual**: `cf_assets.py prompts --generator chatgpt` → prompt bahasa alami per aset (rasio portrait/landscape/square, file referensi yang dilampirkan, cadangan latar hijau, larangan pola kotak-kotak & teks) + `chatgpt_session_starter.txt` + panduan langkah.
- `cf_assets.py set-status` (menyetujui/menolak aset) dan `cutout_image()` yang bisa dipakai ulang; perbaikan peringatan latar tidak seragam di `cutout`.
- `config/image_generators.json` (model, ukuran, estimasi harga, status verified/reported).
- Stage 9 menawarkan pilihan jalur gambar A–D; dokumentasi & 3 unit test baru (termasuk API tiruan lokal).

## 1.0.0 — 2026-12-13

Rilis pertama.

- SKILL.md orkestrator Stage 0–18 dengan mode Guided / Quick / Autopilot, gate keputusan, dan gate wajib (biaya, akses eksternal, audio).
- 19 file referensi (17 tahap + tools & integrasi + referensi script), 26 gaya visual, 6 pass humanizer, panduan ElevenLabs v3 (audio tags, dialog multi-speaker) dan model tanpa tag.
- 19 script Python (18 CLI + cf_common): state proyek, riset (autocomplete, Wikipedia pageviews), skor konsep, estimasi durasi, humanizer lint, tools naskah voice, klien ElevenLabs (dry-run default), analisis & normalisasi audio, sinkronisasi word-level, storyboard, manifest aset (sync/check/placeholder/prompt/link/cutout), renderer FFmpeg 2.5D, subtitle SRT/VTT/ASS karaoke, thumbnail, SEO kit, validasi lintas file, QA, paket ZIP.
- Config batas platform (dengan tingkat keyakinan), model ElevenLabs (verified/reported), pola humanizer ID/EN; 6 JSON Schema; 13 template.
- Contoh proyek Kancil & Buaya; unit test (24) dan uji end-to-end dengan audio sintetis; 3 kasus eval perilaku.
