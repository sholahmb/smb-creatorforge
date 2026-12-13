# CreatorForge — AI Content Production Studio

> **One Idea. Multiple Creative Possibilities. Complete Content Production.**

CreatorForge adalah **Claude Agent Skill** yang mengubah satu ide, kata kunci, tema, artikel, produk, atau gambar referensi menjadi paket konten video siap publikasi: riset → rekomendasi konsep → arahan kreatif → naskah yang di-humanize → naskah ElevenLabs → art direction & character bible → prompt aset → storyboard → motion design → sinkronisasi audio → render video → subtitle → thumbnail → SEO → QA → paket ZIP.

Dirancang untuk kreator YouTube Shorts, TikTok, Instagram Reels, Facebook Reels, dan YouTube long form. Bahasa utama: Indonesia (mengikuti bahasa pengguna).

## Unduh & pasang

| File | Untuk |
|---|---|
| [`dist/creatorforge.skill`](dist/creatorforge.skill) | Claude.ai / Claude Desktop (Settings → Capabilities/Skills → Upload skill) |
| [`dist/creatorforge.zip`](dist/creatorforge.zip) | isi sama; untuk Claude Code (`~/.claude/skills/`) atau Skills API |

Langkah lengkap: [docs/INSTALL.md](docs/INSTALL.md).

## Cara pakai (contoh)

```
aku mau bikin shorts tentang kenapa kucing suka kotak kardus
```
CreatorForge akan meriset, lalu memberi 5–10 konsep berskor dan bertanya:
*"Dari hasil eksplorasi ini, konsep konten mana yang ingin Anda produksi? Pilih A, B, C, D, E, atau gabungkan beberapa konsep."*

Mode kerja: **Guided** (default, Anda memutuskan di setiap tahap penting), **Quick** (Anda hanya memilih konsep), **Autopilot** (skill memutuskan semua kecuali biaya, akses eksternal, dan audio voice-over). Panduan lengkap: [docs/USAGE_GUIDE.md](docs/USAGE_GUIDE.md).

## 20 modul

| # | Modul | # | Modul |
|---|---|---|---|
| 1 | Deep Topic Explorer | 11 | Character Consistency Engine |
| 2 | Trend Research Engine | 12 | Visual Asset & Image Prompt Generator |
| 3 | Keyword Research Engine | 13 | Storyboard Generator |
| 4 | Content Opportunity Analyzer | 14 | Motion Design Director |
| 5 | Creative Recommendation Engine | 15 | Audio Analysis & Synchronization |
| 6 | Audience Intelligence | 16 | Automated Video Production Engine |
| 7 | Storytelling & Scriptwriting Engine | 17 | Subtitle & Caption Generator |
| 8 | Humanizer Engine | 18 | Thumbnail Generator |
| 9 | ElevenLabs Voice-over Director | 19 | Social Media SEO & Publishing Engine |
| 10 | Art Direction Engine | 20 | Quality Assurance Engine |

Pemetaan modul → tahap → file: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Isi repository

```
creatorforge/                 ← folder skill (inilah yang dipasang)
├── SKILL.md                  orkestrator workflow (Stage 0–18), aturan, gate, format respons
├── references/               17 modul tahap + tools-and-integrations + scripts-reference (dibaca saat dibutuhkan)
├── scripts/                  20 script Python (19 CLI + 1 library; stdlib, Pillow & FFmpeg opsional)
├── config/                   defaults, batas platform, model ElevenLabs, pola humanizer
├── schemas/                  JSON Schema: project, concepts, storyboard, asset manifest, seo, words
├── templates/                template laporan riset, konsep, naskah, voice notes, style/character bible, SEO, kredit
├── examples/kancil-buaya/    contoh proyek lengkap sampai storyboard (format referensi)
└── evals/                    3 kasus uji perilaku (tidak ikut dipaketkan)
tests/                        unit test + e2e (audio sintetis → sync → render → QA → paket)
build.py                      validasi + test + paket → dist/
docs/                         INSTALL, USAGE_GUIDE, ARCHITECTURE
```

## Prinsip yang dijaga skill

- **Tidak mengarang data**: setiap klaim riset diberi label *terverifikasi / estimasi / observasi / penilaian editorial* lengkap dengan sumber, tanggal, wilayah, dan keterbatasan akses.
- **Tidak mengklaim produksi palsu**: prompt ≠ gambar; humanizer ≠ "lolos AI detector".
- **Gambar via ChatGPT atau OpenAI API**: prompt manual siap tempel untuk aplikasi ChatGPT, atau pembuatan otomatis lewat OpenAI Images API (reference sheet dulu, estimasi biaya, transparansi/green-screen otomatis). Juga format Midjourney, Flux, SDXL, Ideogram.
- **Biaya selalu minta izin**: tidak ada panggilan berbayar (ElevenLabs, image/video generation) tanpa persetujuan, di mode apa pun. API key tidak pernah diminta lewat chat.
- **Audio adalah jam utama**: storyboard, subtitle, dan video disinkronkan ke voice-over asli.
- **Konsistensi visual**: Visual Style Bible + Character Bible + master prompt per karakter.

## Membangun ulang paket

```
python3 build.py            # validasi + unit test + paket ke dist/
python3 build.py --e2e      # + uji end-to-end (butuh FFmpeg & Pillow)
python3 -m unittest discover -s tests -v
python3 tests/run_e2e.py --keep
```

## Catatan & keterbatasan

- Batas platform (judul, caption, hashtag, durasi, safe zone) di `creatorforge/config/platforms.json` dikumpulkan dari sumber sekunder per Desember 2026 dan diberi tingkat keyakinan; verifikasi di pusat bantuan resmi sebelum publish.
- Daftar model ElevenLabs di `config/elevenlabs_models.json` menandai entri yang belum terverifikasi sebagai `reported`; skill memeriksa model aktual lewat API (`cf_elevenlabs.py models`) bila key tersedia.
- Renderer bawaan membuat animasi 2.5D berbasis layer (kamera, parallax, slide/pop, idle, transisi, teks, subtitle, musik dengan ducking, SFX). Animasi rig/lip-sync/frame-by-frame diarahkan ke Remotion, editor, atau video generation.

Lihat [CHANGELOG.md](CHANGELOG.md).
