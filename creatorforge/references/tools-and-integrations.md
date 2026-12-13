# Tools & Integrations — deteksi, pemakaian, fallback

Prinsip: **pakai yang benar-benar tersedia, jangan berasumsi**. Catat hasil deteksi di `project.json → tools` agar tidak dicek berulang. Setiap tindakan berbayar atau eksternal (generate berbayar, unggah, publikasi, kirim data ke layanan pihak ketiga) **wajib** disetujui pengguna setelah melihat estimasi biaya/dampaknya — termasuk di mode Autopilot.

## 1. Cara mendeteksi

| Kemampuan | Cara cek | Bila tidak ada |
|---|---|---|
| Web search / fetch | lihat daftar tool yang tersedia di sesi (mis. tool web search, web fetch, connector riset) | riset dari pengetahuan umum **dengan label "observasi/editorial"**, minta pengguna memberi link/data, atau gunakan `cf_research.py` bila jaringan mengizinkan |
| Autocomplete / Wikipedia | `cf_research.py suggest …` — kegagalan jaringan dicatat sebagai keterbatasan | lewati, catat di laporan |
| Image generation | tool/MCP/connector gambar di sesi (nama tool berisi image/generate); OpenAI API: env `OPENAI_API_KEY` → `cf_openai_images.py models` (gratis) | ChatGPT manual (`cf_assets.py prompts --generator chatgpt`) atau prompt generator lain + pengguna mengunggah |
| ElevenLabs | env `ELEVENLABS_API_KEY`/`XI_API_KEY`; `cf_elevenlabs.py models` (gratis); atau connector/MCP voice | ElevenLabs Ready Script siap salin + pengguna mengunggah audio |
| Speech-to-text lokal | `which whisper` / `python3 -c "import faster_whisper"` | alignment ElevenLabs (berbayar, izin) atau fallback jeda |
| FFmpeg | `cf_render.py check` | serahkan paket untuk editor (storyboard.md, shotlist.csv, aset, audio, SRT) |
| Pillow | `python3 -c "import PIL"` | `pip install pillow` (minta izin bila lingkungan pengguna); tanpa Pillow: placeholder/cutout/thumbnail tidak tersedia, teks via drawtext |
| Remotion | skill/plugin Remotion terpasang, atau `npx remotion --version` di proyek Node | FFmpeg renderer |
| Video generation | tool/connector video di sesi | gerak 2.5D renderer |
| Musik | file dari pengguna / library berlisensi / tool musik di sesi | rekomendasi arahan musik + pengguna memilih track berlisensi |
| Publikasi | connector platform (YouTube, TikTok, Meta) di sesi | publishing kit siap salin |
| Skill lain | skill humanizer, design, atau platform yang terpasang | jalankan pass internal skill ini |

## 2. Estimasi & persetujuan biaya

Sebelum tindakan berbayar, tampilkan:
```
Rencana: generate voice-over ElevenLabs (eleven_v3), 1 request, ±1.050 karakter.
Estimasi: ±1.050 kredit (tarif per model bisa berbeda; cek paket Anda). Tidak ada biaya sebelum Anda setuju.
A. Setujui  B. Ganti model lebih hemat (flash: ±0,5 kredit/karakter)  C. Saya generate sendiri
```
- Gunakan `cf_voice.py stats` / dry run `cf_elevenlabs.py` untuk angka karakter; tarif kredit di `config/elevenlabs_models.json` adalah perkiraan → sebut sebagai estimasi.
- Gambar: jumlah generate (aset × perkiraan iterasi). OpenAI API: tampilkan dry run `cf_openai_images.py generate` (estimasi USD per gambar & total, ditandai estimasi). Tool lain: sebut harga hanya bila tool memberi informasinya.
- Simpan persetujuan: `cf_project.py approve P audio --note "TTS v3 ±1050 kredit"`.

## 3. Keamanan kredensial

- Jangan minta API key ditempel di chat. Minta pengguna menyetel environment variable, file key lokal (`--key-file`), atau connector resmi.
- Script tidak mencetak/menulis key. Jangan menyimpan key di `project.json`, log, atau paket.

## 4. ElevenLabs (ringkas)

Model & batas: `config/elevenlabs_models.json` (status *verified/reported*; cek `cf_elevenlabs.py models`). Endpoint yang dipakai script: TTS with-timestamps, text-to-dialogue with-timestamps, forced alignment, models, voices. Jika API berubah (404/422), cek dokumentasi resmi dan sesuaikan; laporkan ke pengguna.

## 5. Image generators (catatan umum)

| Generator | Catatan |
|---|---|
| Midjourney | `--ar`, `--no`, `--style raw`; character reference & style reference untuk konsistensi |
| SDXL / Flux (lokal/API) | negative prompt (SDXL), IP-Adapter/ControlNet/LoRA untuk konsistensi; transparansi via model/plugin khusus atau cutout |
| OpenAI Images API (GPT Image) | otomatis via `cf_openai_images.py` (dry run → `--yes`); reference sheet sebagai gambar referensi; transparan native atau green-screen + cutout; model/harga di `config/image_generators.json` (verifikasi) |
| ChatGPT (aplikasi) | manual via `--generator chatgpt`: prompt bahasa alami + session starter + panduan; langganan ChatGPT ≠ API key |
| DALL·E, Ideogram | tanpa negative prompt → "Avoid: …"; edit/inpaint untuk variasi ekspresi; beberapa mendukung latar transparan |
| Lainnya | gunakan `--generator generic`; sesuaikan sintaks |

Fitur generator berubah cepat — sebutkan "bila didukung" dan cek dokumentasi/kemampuan tool yang terhubung.

## 6. Hak & lisensi

- Musik/SFX: hanya yang berlisensi untuk penggunaan ini; catat di `11_publishing/credits.md`.
- Font: lisensi untuk video/komersial (font open source seperti Inter, Montserrat, Poppins umumnya OFL).
- Gambar referensi pengguna: tanyakan hak pakai bila akan dipakai sebagai input image-to-image.
- Suara: jangan mengkloning suara orang tanpa izin tertulis orang tersebut.
