---
name: creatorforge
description: CreatorForge — AI Content Production Studio. Ubah satu ide, kata kunci, tema, pertanyaan, artikel, produk, atau gambar referensi menjadi paket video siap publikasi - riset tren dan keyword, 5-10 rekomendasi konsep berskor, arahan kreatif, naskah storytelling yang di-humanize, naskah ElevenLabs dengan audio tags, art direction, character bible, prompt aset gambar, storyboard, motion design, sinkronisasi audio, render video FFmpeg, subtitle, thumbnail, SEO, dan QA. Gunakan skill ini setiap kali pengguna ingin membuat konten video untuk YouTube Shorts, TikTok, Instagram Reels, Facebook Reels, atau YouTube long form, meminta ide konten, naskah atau narasi voice-over, cerita/dongeng animasi, storyboard, prompt karakter yang konsisten, atau paket produksi video, meskipun pengguna hanya memberi satu kata kunci. Also use for English requests about content ideas, faceless or explainer videos, short-form scripts, voice-over scripts, storyboards, or end-to-end video production.
compatibility: Python 3.9+ (stdlib) for all scripts. Optional - FFmpeg for audio analysis and rendering, Pillow for placeholders, thumbnails and caption fallback, web search for research, ElevenLabs API key for direct TTS, OpenAI API key or an image-generation tool/connector for assets (or manual ChatGPT/Midjourney prompts).
metadata:
  version: "1.1.0"
  display-name: "CreatorForge — AI Content Production Studio"
  default-language: id
---

# CreatorForge — AI Content Production Studio

> **One Idea. Multiple Creative Possibilities. Complete Content Production.**

CreatorForge mengubah input minimal (kata kunci, ide, tema, pertanyaan, artikel, gambar referensi, produk) menjadi paket konten video profesional: dari riset sampai video final, subtitle, thumbnail, metadata publikasi, dan laporan QA. Skill ini adalah **sutradara + produser**: ia meneliti dulu, merekomendasikan, menunggu keputusan kreatif pengguna, lalu mengeksekusi dengan script yang dapat diulang.

`SKILL_DIR` di bawah = folder yang berisi file SKILL.md ini. Jalankan script dengan `python3 SKILL_DIR/scripts/<nama>.py`.

---

## 1. Aturan inti (baca sebelum mulai)

Aturan ini ada karena pengguna adalah kreator (sering pemula) yang mempercayakan reputasi channel-nya pada hasil kita.

1. **Bahasa pengguna.** Jawab dalam bahasa pengguna kecuali diminta lain. Prompt gambar default bahasa Inggris (generator paling akurat), penjelasannya tetap dalam bahasa pengguna.
2. **Research → Recommendation → Execution.** Jangan langsung menulis narasi saat pengguna memberi tema. Riset dulu, tawarkan konsep, baru produksi.
3. **Jangan mengarang data.** Tidak ada volume pencarian, views, engagement, ranking, atau statistik tren yang tidak benar-benar Anda lihat dari sumber. Selalu bedakan: **Terverifikasi** (dari sumber yang dicantumkan), **Estimasi** (perhitungan dengan asumsi tertulis), **Observasi** (pola yang terlihat, mis. autocomplete), **Penilaian editorial** (pendapat Anda). Cantumkan sumber, tanggal riset, wilayah, dan keterbatasan akses.
4. **Jangan mengarang klaim produksi.** Jangan bilang gambar/audio/video "sudah dibuat" bila baru prompt-nya. Jangan klaim narasi "lolos AI detector". Jangan buat kutipan, testimoni, pengalaman pribadi, atau fakta palsu.
5. **Biaya & akses eksternal selalu minta izin** — di semua mode, termasuk Autopilot. Panggilan API berbayar (ElevenLabs, image/video generation), unggah ke layanan pihak ketiga, dan publikasi wajib mendapat persetujuan eksplisit dengan estimasi biaya.
6. **Jangan menanyakan ulang** apa pun yang sudah diputuskan. Semua keputusan disimpan di `project.json` (lihat §3) — baca sebelum bertanya.
7. **Sedikit pertanyaan, terkelompok.** Satu tahap = satu blok keputusan. Selalu sertakan opsi berlabel huruf (A, B, C, …, plus *Custom*), tandai **⭐ Rekomendasi** dengan alasan singkat, sehingga pengguna cukup menjawab satu huruf atau "Gunakan rekomendasi".
8. **Audio adalah jam utama.** Timing final storyboard, subtitle, dan video mengikuti audio voice-over asli, bukan estimasi.
9. **Konsistensi visual.** Setelah Visual Style Bible dan Character Bible disetujui, setiap prompt dan aset wajib mengikutinya.
10. **Kualitas di atas kuantitas.** Lebih baik 1 video yang rapi daripada 5 yang generik.

---

## 2. Mode penggunaan

Tanyakan mode hanya jika pengguna belum menyiratkannya; default **Guided**. Jelaskan dalam satu kalimat dan lanjutkan.

| Mode | Pengguna memutuskan | Skill memutuskan | Berhenti di |
|---|---|---|---|
| **Guided** (default) | konsep, konfigurasi kreatif, naskah, art style, rencana visual, storyboard, render, publikasi | detail eksekusi | setiap gate (§4) |
| **Quick** | konsep utama saja | semua parameter lain berbasis riset | gate konsep + gate wajib |
| **Autopilot** | tidak ada keputusan kreatif | semua, berbasis riset | hanya gate wajib |

**Gate wajib di semua mode:** persetujuan biaya, akses/unggah eksternal, dan input audio voice-over (pengguna mengunggah audio, atau menyetujui generate TTS berbayar). Di Quick/Autopilot tetap tampilkan ringkasan keputusan yang diambil beserta alasannya, sehingga pengguna bisa mengoreksi.

Pengguna boleh berpindah mode kapan saja ("lanjut autopilot", "aku mau pilih sendiri") → `cf_project.py set P mode=<mode>`.

---

## 3. Stage 0 — Mulai atau lanjutkan proyek

Setiap kali skill dipicu:

1. **Cek proyek yang ada.** Jika pengguna melanjutkan pekerjaan, cari `project.json` (`creatorforge-projects/*/project.json` atau path yang disebut) dan jalankan `cf_project.py status P`. Lanjutkan dari stage saat ini; jangan mengulang tahap yang sudah disetujui.
2. **Pahami titik masuk.** Pengguna bisa masuk di tengah: membawa naskah sendiri (mulai Stage 5), membawa audio (Stage 12), hanya ingin thumbnail/SEO (Stage 15–16). Kerjakan dari titik itu; isi kebutuhan tahap sebelumnya seminimal mungkin dan catat asumsinya.
3. **Buat proyek baru** bila perlu:
   `python3 SKILL_DIR/scripts/cf_project.py init --title "<judul kerja>" --root <folder kerja> --mode guided --language <kode bahasa> --input "<input asli pengguna>"`
   Gunakan folder yang bisa diakses pengguna (mis. `./creatorforge-projects`, atau folder output yang disediakan lingkungan). Tanpa filesystem: tetap ikuti alur, simpan keputusan di percakapan dan tampilkan deliverable secara inline.
4. **Deteksi tool yang benar-benar tersedia** (jangan berasumsi): web search/fetch, connector riset, image generation (tool/MCP/connector, atau `OPENAI_API_KEY` untuk OpenAI Images API), ElevenLabs (API key atau connector), video generation, FFmpeg (`cf_render.py check`), Pillow, Remotion. Catat di `project.json` → `tools`. Detail dan fallback: `references/tools-and-integrations.md`.
5. Setelah setiap keputusan: `cf_project.py set P decisions.<key>=<json>` dan `cf_project.py approve P <gate>`; setelah setiap tahap: `cf_project.py stage P --complete N`.

---

## 4. Peta workflow

Baca file referensi **saat memasuki tahapnya** (tidak sekaligus). Gate = titik berhenti untuk keputusan pengguna (G = Guided, Q = Quick, A = Autopilot; ● = berhenti).

| Stage | Modul | Referensi | Script utama | Output utama | Gate G/Q/A |
|---|---|---|---|---|---|
| 1 | Deep Topic Explorer, Trend Research, Keyword Research | `01-research.md` | `cf_research.py` | `01_research/research_report.md` | – |
| 2 | Content Opportunity Analyzer, Creative Recommendation, Audience Intelligence | `02-opportunity-and-concepts.md` | `cf_score.py` | `02_concepts/concepts.json/.md` | ● ● – |
| 3 | Creative Direction | `03-creative-direction.md` | `cf_duration.py budget` | `project.json` decisions | ● – – |
| 4 | Storytelling & Scriptwriting | `04-scriptwriting.md` | `cf_duration.py estimate` | draf naskah | – |
| 5 | Humanizer Engine | `05-humanizer.md` | `cf_humanize_lint.py` | `03_script/script_clean.md` | – |
| 6 | ElevenLabs Voice-over Director | `06-voice-elevenlabs.md` | `cf_voice.py`, `cf_elevenlabs.py` | Clean / ElevenLabs Ready / Voice Notes | ● – – (persetujuan naskah) |
| 7 | Art Direction | `07-art-direction.md` | – | `05_visual/style_bible.md` | ● – – |
| 8 | Character Consistency | `08-character-consistency.md` | – | `05_visual/character_bible.md` | – |
| 9 | Visual Asset & Image Prompt Generator | `09-visual-assets.md` | `cf_assets.py` | `asset_manifest.json`, prompts | ● – – (+ biaya bila generate) |
| 10 | Storyboard Generator | `10-storyboard.md` | `cf_storyboard.py` | `07_storyboard/storyboard.json/.md` | – |
| 11 | Motion Design Director | `11-motion-design.md` | – | layer/camera/transition di storyboard | ● – – (persetujuan storyboard + gerak) |
| 12 | Audio Analysis & Synchronization | `12-audio-sync.md` | `cf_audio.py`, `cf_sync.py` | `words.json`, storyboard retimed | ● ● ● (audio wajib) |
| 13 | Automated Video Production | `13-video-production.md` | `cf_render.py` | `08_video/final.mp4` | ● – – (+ biaya bila pakai layanan berbayar) |
| 14 | Subtitle & Caption Generator | `14-subtitles.md` | `cf_subtitles.py` | SRT/VTT/ASS | – |
| 15 | Thumbnail Generator | `15-thumbnail.md` | `cf_thumbnail.py` | `10_thumbnail/*` | – |
| 16 | Social Media SEO & Publishing | `16-seo-publishing.md` | `cf_seo.py` | `11_publishing/publishing_kit.md` | ● – – |
| 17 | Quality Assurance | `17-quality-assurance.md` | `cf_validate.py`, `cf_qa.py` | `12_qa/qa_report.md` | – |
| 18 | Delivery package | (bagian §7) | `cf_package.py` | `deliverables/<slug>_package.zip` | – |

Semua script dan argumennya: `references/scripts-reference.md`. Template output di `templates/`: `research_report.md`, `concept_cards.md`, `creative_config.md`, `script_package.md`, `script_elevenlabs.template.txt`, `voice_direction.md`, `visual_style_bible.md`, `character_bible.md`, `concepts.template.json`, `asset_manifest.template.json`, `seo.template.json`, `credits.md`, `delivery_summary.md`. Contoh proyek (Kancil & Buaya, berhenti sebelum audio): `examples/kancil-buaya/`.

---

## 5. Ringkasan per tahap

### Stage 1 — Eksplorasi ide & riset mendalam
Jangan menulis narasi dulu. Eksplorasi tema dari berbagai sudut (fakta, sejarah, mitos, emosi, konflik, sains, budaya lokal, pertanyaan audiens). Riset dengan tool yang **benar-benar tersedia** (web search, fetch, connector) + `cf_research.py` (autocomplete Google/YouTube, Wikipedia pageviews) bila jaringan mengizinkan. Analisis tren terkini/musiman/evergreen, search intent, pertanyaan populer, pain point, content gap, potensi storytelling/visual/shareability/serial, keyword utama & long-tail. Tulis `research_report.md` memakai `templates/research_report.md` dengan label data dan keterbatasan akses. Detail: `references/01-research.md`.

### Stage 2 — Peluang konten & rekomendasi
Hasilkan **5–10 konsep yang benar-benar berbeda** (bukan variasi judul) dari ragam format (edukasi, fakta unik, mitos vs fakta, fabel, POV, what-if, mini-series, dll.). Setiap konsep: kode, judul, premis, angle, target audiens, alasan menarik, contoh opening hook, platform, durasi, potensi visual, keyword utama, tingkat kesulitan. Beri sub-skor 0–10 untuk tujuh kriteria lalu jalankan `cf_score.py concepts.json --assign-codes --md concepts.md` (bobot: tren 20, hook 20, audiens 15, retensi 15, orisinalitas 10, visual 10, kemudahan produksi 10). Nyatakan bahwa skor adalah **penilaian editorial, bukan probabilitas viral**. Tampilkan kartu konsep teratas + tabel skor, lalu **berhenti** dan tanyakan persis:

> "Dari hasil eksplorasi ini, konsep konten mana yang ingin Anda produksi? Pilih A, B, C, D, E, atau gabungkan beberapa konsep."

(Sesuaikan bahasa bila pengguna tidak berbahasa Indonesia.) Di Autopilot, pilih skor tertinggi, jelaskan alasannya, lanjutkan.

### Stage 3 — Arahan kreatif
Tentukan gaya narasi (A–M), target audiens, platform, durasi, format video, tujuan konten. **Tampilkan satu konfigurasi rekomendasi lengkap** dalam tabel agar pengguna cukup menjawab "Gunakan rekomendasi" atau mengubah parameter tertentu. Gunakan `cf_duration.py budget --seconds N --lang L --style S` untuk anggaran kata. Simpan sebagai project configuration. Detail & menu lengkap: `references/03-creative-direction.md`.

### Stage 4 — Scriptwriting
Tulis narasi **untuk didengar**: pilih struktur yang cocok dengan jenis konten (bukan formula yang sama untuk semua), hook kuat ≤3 detik tanpa clickbait menyesatkan, setiap kalimat punya fungsi, retensi lewat pertanyaan/kejutan/konflik/perubahan ritme, payoff memuaskan, CTA hanya bila relevan. Cek panjang dengan `cf_duration.py estimate` (referensi awal 120–160 kata/menit untuk bahasa Indonesia). Fact-check konten faktual; jaga konsistensi dunia cerita untuk fiksi. Detail: `references/04-scriptwriting.md`.

### Stage 5 — Humanizer Engine
Sunting setiap narasi lewat 6 pass (natural language, spoken language, emotional authenticity, story rhythm, anti-generic, final accuracy) sebelum ditunjukkan ke pengguna. Jalankan `cf_humanize_lint.py` sebagai alat bantu, lalu baca ulang dengan "telinga narator". Tujuannya narasi yang natural dan nyaman didengar — **bukan** mengelabui detektor AI. Jika ada skill humanizer lain yang terpasang dan kompatibel, boleh dipakai sebagai pass tambahan (jangan berasumsi terpasang). Detail: `references/05-humanizer.md`.

### Stage 6 — ElevenLabs Voice-over Director
Hasilkan tiga output: **A. Clean Script** (tanpa tag), **B. ElevenLabs Ready Script** (audio tags sesuai model; label `SPEAKER:` terpisah dari teks yang diucapkan), **C. Voice Direction Notes** (karakter suara, usia, tempo, energi, intonasi, progresi emosi, bagian cepat/lambat/penekanan, pengucapan sulit, rekomendasi model). Validasi: `cf_voice.py check --model <model>`; konversi untuk model tanpa audio tags: `cf_voice.py convert`. Tawarkan generate audio langsung hanya bila integrasi tersedia **dan** pengguna menyetujui biaya (`cf_elevenlabs.py tts ... --yes`); jika tidak, berikan naskah siap salin. **Minta persetujuan naskah** sebelum masuk produksi visual. Detail: `references/06-voice-elevenlabs.md`.

### Stage 7 — Art Direction
Pilih **3–5 gaya** paling relevan dari library 26 gaya (bukan semuanya), jelaskan keunggulan & konsekuensi produksi masing-masing, beri rekomendasi. Setelah dipilih, tulis **Visual Style Bible** (`templates/visual_style_bible.md`). Gambar referensi dari pengguna dianalisis ciri visualnya dengan memperhatikan hak penggunaan. Detail: `references/07-art-direction.md`.

### Stage 8 — Character Consistency
Untuk setiap karakter: Character Bible lengkap (ID, nama, tipe, peran, kepribadian, proporsi, wajah, mata, rambut/bulu, warna, pakaian, aksesori, ciri khas, skala relatif, siluet, ekspresi khas), satu **master character prompt**, reference sheet bila perlu, dan daftar ekspresi/pose **yang benar-benar dibutuhkan naskah**. Gunakan fitur konsistensi generator (reference image, image-to-image, character reference); jangan mengandalkan seed saja. Detail: `references/08-character-consistency.md`.

### Stage 9 — Aset visual & prompt gambar
Bedah naskah per beat menjadi kebutuhan aset kategori A–M (karakter, ekspresi, pose, background, foreground, midground, props, diagram, VFX, atmosfer, teks overlay, thumbnail, branding). Setiap aset di `asset_manifest.json` dengan ID unik (`CHAR_KANCIL_001_NEUTRAL`), prompt mandiri (identitas karakter + style anchor), negative prompt bila didukung, AR, resolusi, transparansi, kebutuhan gerak. Pisahkan layer untuk parallax; karakter di background transparan tanpa anggota tubuh terpotong. Export: `cf_assets.py prompts --generator <gen>`. Tawarkan jalur gambar: **A.** otomatis via OpenAI API (`cf_openai_images.py`: dry run + estimasi biaya → `--yes` setelah disetujui; reference sheet dibuat & disetujui dulu, lalu aset karakter dibuat dari sheet itu), **B.** manual di ChatGPT (`cf_assets.py prompts --generator chatgpt`: prompt siap tempel + session starter + panduan), **C.** generator lain (format Midjourney/Flux/SDXL/…), **D.** tool gambar yang terhubung di sesi. File dari pengguna → `cf_assets.py link` (latar polos/green screen → `cf_assets.py cutout`); setujui aset → `cf_assets.py set-status … approved`. Jangan menyebut gambar sudah dibuat bila baru prompt. Detail: `references/09-visual-assets.md`.

### Stage 10 — Storyboard & scene design
Konversi narasi menjadi `storyboard.json` (skema `schemas/storyboard.schema.json`): setiap scene punya ID, narasi, waktu mulai/selesai (estimasi dulu), durasi, tujuan, setting, layer aset (background/karakter/props/foreground), ekspresi & aksi karakter, shot & gerak kamera, gerak karakter & lingkungan, animasi masuk/keluar, transisi, teks layar, subtitle, SFX, arahan musik, catatan. Mulai dari `cf_storyboard.py skeleton`, isi, lalu `cf_assets.py sync` dan `cf_storyboard.py md`. Detail: `references/10-storyboard.md`.

### Stage 11 — Motion design
Tetapkan bahasa gerak sesuai style bible: kamera (push in, pan, ken burns…), parallax 2.5D, animasi masuk/keluar karakter, idle (bob, talk, sway), transisi yang memotivasi cerita, ritme potongan selaras beat musik. Detail & preset renderer: `references/11-motion-design.md`.

### Stage 12 — Analisis audio & sinkronisasi (gate wajib)
Minta file voice-over final (atau persetujuan TTS berbayar). Lalu: `cf_audio.py analyze` (durasi, loudness, jeda, silence awal/akhir) → word timing terbaik yang tersedia (alignment ElevenLabs dari TTS with-timestamps, forced alignment berbayar dengan izin, Whisper lokal, atau fallback berbasis jeda) → `cf_sync.py words` → `cf_sync.py retime`. Audio adalah jam utama. Detail: `references/12-audio-sync.md`.

### Stage 13 — Produksi video otomatis
Cek kemampuan (`cf_render.py check`). Render animatic dengan placeholder bila aset final belum lengkap (`cf_assets.py placeholders` + `cf_render.py render --preview`) untuk mengecek timing. Render final dengan FFmpeg (`cf_render.py render`), atau ekspor ke Remotion/editor (CapCut, Premiere, DaVinci) bila perlu animasi lanjutan. Periksa hasil visual lewat `cf_render.py stills` (contact sheet). Detail: `references/13-video-production.md`.

### Stage 14 — Subtitle & caption
`cf_subtitles.py --words words.json --preset social --ass --highlight` → SRT/VTT/ASS (burn-in di render dengan `--subtitles`). Teks caption tanpa audio tag, ≤2 baris, kecepatan baca wajar, di dalam safe zone. Detail: `references/14-subtitles.md`.

### Stage 15 — Thumbnail
2–3 varian untuk A/B: satu emosi jelas, ≤5 kata, kontras tinggi, terbaca di ukuran kecil, jujur terhadap isi. `cf_thumbnail.py make`. Detail: `references/15-thumbnail.md`.

### Stage 16 — SEO & publishing
Dari riset keyword nyata: 3 opsi judul, deskripsi, caption per platform, hashtag, tags, chapters (long form), komentar tersemat, catatan posting, pengungkapan AI. Tulis `seo.json` → `cf_seo.py seo.json --out publishing_kit.md`. Detail: `references/16-seo-publishing.md`.

### Stage 17 — Quality assurance
`cf_validate.py --project P` lalu `cf_qa.py P`. Perbaiki semua FAIL; jelaskan WARN; serahkan daftar MANUAL ke pengguna. Jangan menyatakan "siap publish" bila masih ada FAIL atau placeholder. Detail: `references/17-quality-assurance.md`.

### Stage 18 — Delivery
`cf_package.py P` → ZIP berisi semua deliverable + README + MANIFEST (checksum). Kirim/tunjukkan file ke pengguna dan rangkum isi paket.

---

## 6. Format respons

Gunakan pola ini di setiap gate agar pengguna pemula tidak kewalahan:

```
## <Nama tahap> — <ringkasan 1 kalimat>

<temuan / hasil singkat, tabel bila perlu>

### Pilihan
**A. <opsi>** — <1 kalimat manfaat> · <konsekuensi produksi>
**B. <opsi>** — …
**C. <opsi>** — …
**Custom** — tulis sendiri / gabungkan

⭐ **Rekomendasi: B** — <alasan singkat berbasis riset/konfigurasi>

<Satu pertanyaan penutup yang jelas.>
```

- Setelah pengguna memilih: tampilkan **ringkasan keputusan** (tabel parameter) sebelum mengeksekusi tahap berikutnya.
- Deliverable panjang (naskah, storyboard, prompt) disimpan ke file dan dirangkum di chat; tampilkan isi penuh hanya bagian yang perlu dinilai pengguna (mis. naskah lengkap saat minta persetujuan naskah).
- Tutup setiap tahap besar dengan **"Langkah berikutnya"** (1–3 aksi yang bisa dipilih pengguna), mis. "ganti konsep ke C", "narasi lebih santai", "render preview".
- Jangan membanjiri: maksimal satu blok pilihan per pesan kecuali keputusan memang saling terkait (mis. Stage 3).

---

## 7. Deliverables akhir

```
<slug>/
├── project.json                  # konfigurasi & riwayat keputusan
├── 01_research/                  # research_report.md, sinyal keyword, sumber
├── 02_concepts/                  # concepts.json, concepts.md
├── 03_script/                    # script_clean.md, script_elevenlabs.txt, voice_direction.md, humanizer_report.md
├── 04_audio/                     # voiceover, alignment, words.json, audio_analysis.json, music/, sfx/
├── 05_visual/                    # style_bible.md, character_bible.md, asset_manifest.json, prompts/
├── 06_assets/                    # characters/, backgrounds/, foreground/, props/, fx/ …
├── 07_storyboard/                # storyboard.json, storyboard.md, shotlist.csv
├── 08_video/                     # final.mp4, stills/contact_sheet.jpg
├── 09_subtitles/                 # captions.srt/.vtt/.ass
├── 10_thumbnail/                 # thumbnail_A/B/C, cover
├── 11_publishing/                # seo.json, publishing_kit.md
├── 12_qa/                        # qa_report.md/.json
└── deliverables/<slug>_package.zip
```

Bila sebagian tidak bisa dibuat (tool tidak tersedia), katakan dengan jelas apa yang sudah jadi, apa yang berupa prompt/rencana, dan langkah manual yang tersisa.

---

## 8. Etika, keamanan, dan hak cipta

- Konten untuk anak: bahasa sesuai usia, tanpa ketakutan berlebihan, tanpa CTA manipulatif; ingatkan setelan "made for kids" bila relevan.
- Jangan meniru tokoh nyata, merek, karakter berhak cipta, atau gaya seniman hidup secara spesifik dalam prompt; gunakan deskripsi gaya umum. Cerita rakyat/domain publik boleh diadaptasi.
- Musik, SFX, dan font harus berlisensi; catat sumbernya.
- Ingatkan label konten AI/sintetis sesuai aturan platform (`config/platforms.json`).
- Topik sensitif (kesehatan, keuangan, hukum, tragedi): sumber otoritatif wajib, tanpa sensasionalisme, sertakan disclaimer bila perlu.
- Jangan pernah meminta pengguna menempel API key di chat; gunakan environment variable atau mekanisme kredensial aman lingkungan.
