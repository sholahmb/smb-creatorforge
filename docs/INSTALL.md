# Instalasi CreatorForge

Paket: `dist/creatorforge.skill` dan `dist/creatorforge.zip` (isi identik; folder akar `creatorforge/` berisi `SKILL.md`). Checksum: `dist/SHA256SUMS.txt`.

## Claude.ai / Claude Desktop

1. Pastikan fitur Skills dan *code execution / file creation* aktif (Settings → Capabilities). Untuk akun organisasi, admin mungkin perlu mengizinkan skill kustom.
2. Settings → Capabilities → Skills → **Upload skill** → pilih `creatorforge.zip` (atau buka file `creatorforge.skill` dari chat dan pilih simpan sebagai skill bila tombolnya tersedia).
3. Aktifkan skill **creatorforge**.
4. Uji: ketik *"bikin ide konten shorts tentang kopi susu gula aren"*.

Nama menu di aplikasi bisa berubah; cari bagian "Skills".

## Claude Code

```bash
# skill pribadi (semua proyek)
mkdir -p ~/.claude/skills && unzip dist/creatorforge.zip -d ~/.claude/skills/
# atau skill proyek (dibagikan lewat git)
mkdir -p .claude/skills && unzip dist/creatorforge.zip -d .claude/skills/
```
Mulai sesi baru; skill dipicu otomatis dari deskripsinya, atau sebut "pakai CreatorForge".

## Claude API (Skills API / Agent SDK)

Unggah folder `creatorforge/` (atau ZIP-nya) sebagai custom skill sesuai dokumentasi Agent Skills terbaru, lalu aktifkan bersama tool code execution. Script memerlukan Python 3.9+; FFmpeg/Pillow opsional (lihat di bawah).

## Dependensi opsional

| Kebutuhan | Untuk | Pasang |
|---|---|---|
| Python 3.9+ | semua script | biasanya sudah ada |
| Pillow | placeholder, cutout latar, teks layar, thumbnail, contact sheet | `pip install pillow` |
| FFmpeg ≥4.3 (dengan libass, libx264) | analisis audio, render video, subtitle burn-in | `apt install ffmpeg` / `brew install ffmpeg` / ffmpeg.org |
| Whisper / faster-whisper | word timing lokal gratis | `pip install faster-whisper` |
| ElevenLabs API key | TTS langsung + timestamp (berbayar, selalu minta izin) | set env `ELEVENLABS_API_KEY` — jangan tempel di chat |
| OpenAI API key | pembuatan gambar otomatis (berbayar, selalu minta izin) | buat key di platform.openai.com (tagihan terpisah dari langganan ChatGPT), set env `OPENAI_API_KEY` — jangan tempel di chat |
| Web search / connector | riset tren | aktifkan di aplikasi Claude |

Cek kemampuan lingkungan: `python3 creatorforge/scripts/cf_render.py check`.

## Verifikasi instalasi (opsional, dari repository)

```bash
python3 build.py --e2e
```
