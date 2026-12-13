# Panduan Penggunaan CreatorForge

## 1. Mulai dari mana saja

| Yang Anda punya | Contoh pesan | Mulai di |
|---|---|---|
| Satu kata kunci/tema | "dongeng kancil", "AI untuk UMKM" | Stage 1 riset |
| Judul / pertanyaan | "kenapa langit biru?" | Stage 1 |
| Artikel / link / produk | tempel teks atau link | Stage 1 (riset dari sumber) |
| Naskah sendiri | "rapikan naskah ini + versi ElevenLabs" | Stage 5 humanizer |
| File audio voice-over | "ini VO-nya, buatkan videonya" | Stage 12 sinkronisasi |
| Gambar referensi | "gaya visualnya seperti ini" | Stage 7 art direction |
| Hanya butuh SEO/thumbnail | "buatkan judul & caption" | Stage 15–16 |

## 2. Mode

- **Guided** (default): berhenti di setiap keputusan penting dengan opsi A/B/C + ⭐ rekomendasi.
- **Quick**: Anda memilih konsep; sisanya diputuskan skill dari riset.
- **Autopilot**: skill memutuskan semuanya, tetapi **tetap** meminta izin untuk biaya, akses eksternal, dan audio voice-over.

Ganti kapan saja: "lanjut autopilot", "aku mau pilih sendiri".

## 3. Alur Guided singkat

1. **Riset** → laporan dengan label data & sumber.
2. **Konsep** → 5–10 konsep berskor editorial → Anda pilih (atau gabungkan).
3. **Konfigurasi kreatif** → satu tabel rekomendasi → "Gunakan rekomendasi" atau ubah baris tertentu.
4. **Naskah** → ditulis untuk didengar → di-humanize (6 pass) → 3 output: Clean Script, ElevenLabs Ready Script, Voice Notes → **Anda setujui naskah**.
5. **Art direction** → 3–5 gaya relevan → Visual Style Bible.
6. **Karakter & aset** → Character Bible, master prompt, daftar aset & prompt → generate (bila ada tool & Anda setuju biaya) atau unggah sendiri.
7. **Storyboard & motion** → per scene: aset, kamera, gerak, transisi, teks, SFX, musik.
8. **Audio** → unggah VO atau setujui TTS berbayar → analisis → sinkronisasi.
9. **Video** → animatic (placeholder) untuk cek timing → render final.
10. **Subtitle, thumbnail, SEO** → SRT/VTT/ASS, 2–3 varian thumbnail, publishing kit per platform.
11. **QA** → laporan PASS/WARN/FAIL/MANUAL → **paket ZIP**.

## 4. Tanpa API key apa pun

Semua tetap berjalan: Anda menerima naskah siap salin ke ElevenLabs, prompt gambar siap salin ke generator pilihan Anda (Midjourney, SDXL, Flux, DALL·E, Ideogram, dll.), storyboard, dan shot list. Setelah Anda mengunggah audio & gambar, skill menyinkronkan dan merender videonya (bila FFmpeg tersedia) atau menyiapkan paket untuk CapCut/Premiere/DaVinci.

## 5. Membuat gambar dengan ChatGPT / OpenAI

Di tahap aset visual, skill menawarkan pilihan:

| Opsi | Cara | Biaya |
|---|---|---|
| **A. Otomatis — OpenAI API** | Set `OPENAI_API_KEY`. Skill membuat reference sheet karakter → Anda setujui → aset lain dibuat otomatis dari sheet itu, disimpan dengan nama file yang benar. | Per gambar, ditagih di akun API OpenAI; estimasi ditampilkan dan harus Anda setujui dulu |
| **B. Manual — aplikasi ChatGPT** | Skill memberi `prompts_chatgpt.md` (prompt siap tempel + rasio + file referensi yang dilampirkan) dan `chatgpt_session_starter.txt`. Anda generate di ChatGPT, unduh PNG, unggah ke Claude. | Kuota langganan ChatGPT Anda |
| C. Generator lain | Prompt format Midjourney/Flux/SDXL/Ideogram | sesuai layanan |

Langganan ChatGPT Plus/Pro **bukan** API key — API ditagih terpisah di platform.openai.com.

## 6. Tips

- Sebut platform & durasi di pesan pertama agar tidak ditanya.
- Unggah gambar dengan latar polos/green screen bila generator Anda tidak mendukung transparansi; skill bisa menghapus latarnya.
- Revisi naskah setelah audio dibuat berarti audio harus dibuat ulang — setujui naskah dengan teliti.
- Skor konsep adalah penilaian editorial, bukan jaminan viral.

## 7. Folder proyek

Lihat `creatorforge/references/scripts-reference.md` (bagian "Struktur folder proyek") dan contoh di `creatorforge/examples/kancil-buaya/`.
