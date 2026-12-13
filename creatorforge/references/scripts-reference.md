# Referensi Script CreatorForge

Semua script: Python 3.9+ stdlib; **Pillow** untuk gambar (placeholder, cutout, teks, thumbnail, contact sheet); **FFmpeg/ffprobe** untuk audio & video. Jalankan dari folder proyek; `SKILL_DIR` = folder skill ini. Setiap script punya `--help` dengan detail lengkap. Kode keluar: 0 = ok, 2 = error validasi (bila relevan).

## Daftar isi
- Proyek & state · Riset & konsep · Naskah & voice · Visual · Storyboard & sinkronisasi · Produksi · Publikasi, QA & paket · Struktur folder proyek

## Proyek & state

| Script | Perintah utama |
|---|---|
| `cf_project.py` | `init --title T [--root DIR] [--mode guided|quick|autopilot] [--language id] [--country ID] [--input "..."]` → membuat folder proyek + `project.json` |
| | `set P key.path=value …` (nilai JSON bila bisa) · `get P [key]` · `stage P --complete N [--current M]` · `approve P concept|creative_config|script|art_style|visual_plan|storyboard|audio|render|publish [--note]` · `note P "teks"` · `status P` |
| `cf_validate.py` | `FILE [--type …]` atau `--project P` (skema + cek lintas file) |

## Riset & konsep

| Script | Perintah |
|---|---|
| `cf_research.py` | `suggest "topik" --hl id --gl ID --sources google,youtube [--expand questions|alphabet] --out 01_research/suggest.json` (autocomplete; bukan volume) |
| | `pageviews "Artikel" --project id.wikipedia --days 90 --out 01_research/wiki.json` (perhatian publik, bukan volume pencarian) |
| | `report a.json b.json --out 01_research/signals.md` (tabel bukti + keterbatasan akses) |
| `cf_score.py` | `concepts.json [--assign-codes] [--out ranked.json] [--md concepts.md]` (skor editorial berbobot 0–100) |

## Naskah & voice

| Script | Perintah |
|---|---|
| `cf_duration.py` | `estimate FILE|"teks" --lang id --style humorous [--target 60] [--json]` · `budget --seconds 60 --lang id --style S` · `styles --lang id` |
| `cf_humanize_lint.py` | `FILE --lang id [--out report.md] [--json] [--strict]` (alat bantu sunting; bukan detektor AI) |
| `cf_voice.py` | `clean script.txt [--no-speakers] --out script_clean.md` · `check script.txt --model eleven_v3` · `convert script.txt --to eleven_multilingual_v2 --out v2.txt` · `dialogue script.txt --voices A=id,B=id --out dialogue.json` · `chunk script.txt --max-chars 4500 --outdir chunks/` · `stats script.txt --model M` |
| `cf_elevenlabs.py` | gratis: `models` · `voices [--search q]` — **berbayar (dry run tanpa `--yes`)**: `tts --text-file F --voice-id V --model M --out vo.mp3 [--yes]` · `dialogue --json dialogue.json --model M --out vo.mp3 [--yes]` · `align --audio vo.mp3 --text-file clean.md --out al.json [--yes]` · key: env `ELEVENLABS_API_KEY` atau `--key-file` |

## Visual

| Script | Perintah |
|---|---|
| `cf_assets.py` | `sync manifest.json storyboard.json` (aset storyboard ↔ manifest, isi `scenes`) |
| | `check manifest.json --root P [--strict]` (ID, prompt, file, transparansi, terpotong, resolusi) |
| | `placeholders manifest.json --root P [--only-missing]` (gambar label untuk animatic) |
| | `prompts manifest.json --generator generic|midjourney|sdxl|flux|dalle|ideogram|openai|chatgpt --outdir 05_visual/prompts` (MD + CSV + JSON) |
| | `link manifest.json ASSET_ID file.png --root P [--status uploaded|generated|approved] [--source "..."]` |
| | `prompts … --generator chatgpt` → prompt manual ChatGPT + `chatgpt_session_starter.txt` + panduan |
| | `set-status manifest.json ID[,ID] approved|rejected|… [--note]` (mis. menyetujui reference sheet) |
| | `cutout in.png --out 06_assets/characters/ID.png [--color auto|#00FF00] [--tolerance 48] [--softness 36] [--mode auto|flood|global] [--feather 1] [--trim 24]` (hapus latar polos/green screen) |

| `cf_openai_images.py` | gratis: `models` — **berbayar (dry run tanpa `--yes`)**: `generate manifest.json --root P [--category reference_sheet] [--assets ID,ID] [--force] [--quality low|medium|high] [--model M] [--green-screen] [--no-reference] [--max-images 20] [--yes]` · `one --prompt "..." --out f.png [--aspect 9:16] [--reference ref.png] [--transparent] [--yes]` · key: env `OPENAI_API_KEY` atau `--key-file` |

## Storyboard & sinkronisasi

| Script | Perintah |
|---|---|
| `cf_storyboard.py` | `skeleton script_clean.md --aspect 9:16 --out storyboard.json [--per-scene 2]` · `estimate storyboard.json --lang id --style S [--target 60]` · `md storyboard.json --out storyboard.md` · `csv storyboard.json --out shotlist.csv` |
| `cf_audio.py` | `analyze vo.mp3 --out audio_analysis.json [--beats]` · `normalize in.wav --out out.wav [--trim] [--lufs -14] [--tp -1.5]` · `probe file` |
| `cf_sync.py` | `words alignment_or_transcript.json --out words.json` · `retime storyboard.json --words words.json --audio vo.mp3` · `retime … --analysis audio_analysis.json` · `retime … --duration 58.2` |

## Produksi

| Script | Perintah |
|---|---|
| `cf_render.py` | `check` (kemampuan FFmpeg/Pillow/font) · `render P [--preview] [--subtitles captions.ass] [--out 08_video/final.mp4] [--no-music] [--scenes S01,S02] [--keep-temp]` · `stills P --video V [--outdir 08_video/stills]` (+ contact_sheet.jpg) |
| `cf_subtitles.py` | `--words words.json --preset social|standard|karaoke --outdir 09_subtitles [--ass] [--highlight] [--width W --height H]` · `--storyboard storyboard.json …` (perkiraan) · `check captions.srt [--preset social]` |
| `cf_thumbnail.py` | `make --bg BG.png [--cutout CHAR.png] --text "Teks *highlight*" --preset youtube|shorts_cover|reels_cover|square|feed_4x5 [--variants 3] [--sub "..."] [--accent "#FFD400"] [--guides] --outdir 10_thumbnail` · `check thumb.png --preset youtube` |

## Publikasi, QA & paket

| Script | Perintah |
|---|---|
| `cf_seo.py` | `seo.json [--out publishing_kit.md] [--json]` (batas platform, keyword, hashtag, tags, chapters, disclosure) |
| `cf_qa.py` | `P [--out 12_qa/qa_report.md] [--json]` (PASS/WARN/FAIL/MANUAL/SKIP) |
| `cf_package.py` | `P [--out deliverables/x.zip] [--include-intermediates] [--no-assets]` (README + MANIFEST SHA-256) |

## Struktur folder proyek (dibuat oleh `cf_project.py init`)

```
<slug>/
  project.json
  01_research/      research_report.md, suggest.json, signals.md
  02_concepts/      concepts.json, concepts.md
  03_script/        script_clean.md, script_elevenlabs.txt, voice_direction.md, humanizer_report.md
  04_audio/         voiceover.*, *.alignment.json, words.json, audio_analysis.json, music/, sfx/
  05_visual/        style_bible.md, character_bible.md, asset_manifest.json, prompts/
  06_assets/        characters/(reference/) backgrounds/ foreground/ midground/ props/ diagrams/ fx/ overlays/ thumbnail/ branding/
  07_storyboard/    storyboard.json, storyboard.md, shotlist.csv
  08_video/         animatic.mp4, final.mp4, stills/
  09_subtitles/     captions.srt, captions.vtt, captions.ass
  10_thumbnail/     thumbnail_A.png …
  11_publishing/    seo.json, publishing_kit.md, credits.md
  12_qa/            qa_report.md, qa_report.json
  deliverables/     <slug>_package.zip
```
