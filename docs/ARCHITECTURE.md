# Arsitektur CreatorForge

## Progressive disclosure

1. **Frontmatter** (`name`, `description`) — selalu dimuat; memicu skill untuk permintaan konten video (ID & EN).
2. **SKILL.md** (<220 baris) — aturan inti, mode & gate, Stage 0 (resume/titik masuk/deteksi tool), peta workflow, ringkasan per tahap, format respons, deliverables, etika.
3. **references/** — detail per tahap, dibaca hanya saat tahap itu berjalan.
4. **scripts/** — pekerjaan deterministik dijalankan tanpa memuat kodenya ke konteks.
5. **config/**, **schemas/**, **templates/** — data, kontrak file, dan format output.

## Modul → tahap → file

| Modul | Stage | Referensi | Script |
|---|---|---|---|
| Deep Topic Explorer, Trend Research, Keyword Research | 1 | 01-research.md | cf_research.py |
| Content Opportunity Analyzer, Creative Recommendation, Audience Intelligence | 2 | 02-opportunity-and-concepts.md | cf_score.py |
| (Creative direction) | 3 | 03-creative-direction.md | cf_duration.py budget |
| Storytelling & Scriptwriting | 4 | 04-scriptwriting.md | cf_duration.py estimate |
| Humanizer | 5 | 05-humanizer.md | cf_humanize_lint.py |
| ElevenLabs Voice-over Director | 6 | 06-voice-elevenlabs.md | cf_voice.py, cf_elevenlabs.py |
| Art Direction | 7 | 07-art-direction.md | – |
| Character Consistency | 8 | 08-character-consistency.md | cf_assets.py |
| Visual Asset & Image Prompt Generator | 9 | 09-visual-assets.md | cf_assets.py, cf_openai_images.py |
| Storyboard Generator | 10 | 10-storyboard.md | cf_storyboard.py |
| Motion Design Director | 11 | 11-motion-design.md | (cf_render.py presets) |
| Audio Analysis & Synchronization | 12 | 12-audio-sync.md | cf_audio.py, cf_sync.py |
| Automated Video Production | 13 | 13-video-production.md | cf_render.py |
| Subtitle & Caption Generator | 14 | 14-subtitles.md | cf_subtitles.py |
| Thumbnail Generator | 15 | 15-thumbnail.md | cf_thumbnail.py |
| Social Media SEO & Publishing | 16 | 16-seo-publishing.md | cf_seo.py |
| Quality Assurance | 17 | 17-quality-assurance.md | cf_validate.py, cf_qa.py |
| (Delivery) | 18 | 17-quality-assurance.md §6 | cf_package.py |

## State & gate

`project.json` (skema `schemas/project.schema.json`) menyimpan mode, input asli, keputusan (`decisions`), tool yang terdeteksi, stage selesai, dan status gate. Gate: `concept`, `creative_config`, `script`, `art_style`, `visual_plan`, `storyboard`, `audio`, `render`, `publish`. Mode menentukan gate mana yang berhenti (Guided: semua; Quick: concept + audio; Autopilot: audio). Persetujuan biaya & akses eksternal berlaku di semua mode. Skill membaca `project.json` sebelum bertanya sehingga keputusan tidak ditanyakan ulang.

## Kontrak data antar-tahap

```
research_report.md ─► concepts.json ─► project.json decisions
script_elevenlabs.txt ─► script_clean.md ─► storyboard.json (narration)
asset_manifest.json ◄─sync─► storyboard.json (layers)
voiceover + alignment ─► words.json ─► storyboard.json (start/end, timing_source)
storyboard.json + 06_assets + 04_audio + captions.ass ─► final.mp4
words.json ─► captions.srt/.vtt/.ass
seo.json ─► publishing_kit.md
semua ─► qa_report.md ─► <slug>_package.zip
```

## Renderer (cf_render.py)

Per scene: background → `zoompan` (supersample 2×, easing smoothstep) → overlay layer PNG (scale/fit, enter/exit slide/pop/fade, idle bob/talk/sway/hover/shake, drift) → teks layar (Pillow PNG, fallback drawtext). Scene dirangkai dengan `xfade` (offset = waktu mulai scene, terkuantisasi ke frame). Audio: VO (`apad`) + musik (`stream_loop`, `sidechaincompress` ducking) + SFX (`adelay`) → `amix` → `loudnorm` −14 LUFS → AAC. Subtitle ASS via libass (fallback overlay Pillow dari SRT). Output H.264 yuv420p `+faststart`.

## Keputusan desain

- **Stdlib-first**: semua script jalan di Python polos; Pillow/FFmpeg hanya untuk fitur gambar/video, dengan fallback dan pesan jelas.
- **Dry-run default** untuk panggilan berbayar ElevenLabs & OpenAI (`--yes` wajib); `cf_openai_images.py` juga menolak membuat aset karakter sebelum reference sheet ada & disetujui agar kebijakan "minta izin biaya" juga ditegakkan di level script.
- **Tidak ada angka karangan**: `cf_research.py` hanya melaporkan apa yang dikembalikan endpoint publik dan mencatat kegagalan akses sebagai keterbatasan.
- **Validasi lintas file** (`cf_validate.py --project`) menangkap ketidakcocokan sebelum render mahal.

## Catatan tentang prompt asli

Prompt master yang diterima terpotong di bagian Stage 10 (setelah "Background music direct…"). Tahap 11–18 disusun dari daftar 20 modul dan prinsip yang sudah dinyatakan di prompt (audio-driven production, ready-to-publish deliverables, QA).
