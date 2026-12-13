# Stage 3 — Creative Direction

Tujuan: mengunci konfigurasi kreatif dalam **satu blok keputusan** dengan rekomendasi lengkap, sehingga pengguna cukup menjawab "Gunakan rekomendasi".

## 1. Menu gaya narasi

| Kode | Gaya | Cocok untuk | Catatan delivery |
|---|---|---|---|
| A | Storytelling natural & conversational | hampir semua, vlog-style, edukasi ringan | seperti bercerita ke teman |
| B | Curiosity-driven | fakta unik, misteri, sains | open loop, jeda sebelum jawaban |
| C | Fun educational | anak, pelajar, konsep sulit | analogi sehari-hari, ritme ceria |
| D | Cinematic documentary | sejarah, alam, tokoh | kalimat bergambar, tempo tenang |
| E | Emotional storytelling | kisah inspiratif, keluarga | detail konkret, kontras emosi |
| F | Humorous & witty | hiburan, komedi, fabel | timing, punchline, tidak memaksa |
| G | Fast-paced & energetic | tips, listicle, tren | kalimat pendek, potongan cepat |
| H | Calm & reflective | self-improvement, spiritual, ASMR-ish | jeda panjang, nada hangat |
| I | Interactive dialogue | fabel, drama, Q&A | banyak pembicara (multi-voice) |
| J | Children's storytelling | 3–8 tahun | kosakata sederhana, pengulangan, aman |
| K | Professional & authoritative | bisnis, finansial, kesehatan | presisi, sumber kuat |
| L | Persuasive promotional storytelling | produk/jasa | problem→solusi, bukti nyata, CTA jelas |
| M | Custom / kombinasi | — | sebut kombinasi, mis. "F + I" |

## 2. Parameter lain

- **Target audiens**: anak-anak · remaja · dewasa · keluarga · profesional · masyarakat umum · niche khusus (sebutkan).
- **Platform**: YouTube Shorts · YouTube Long Form · TikTok · Instagram Reels · Facebook Reels · Multi-platform.
- **Durasi**: 15 · 30 · 45 · 60 · 90 detik · 3 · 5 · 10 menit · custom.
- **Format**: 9:16 portrait · 16:9 landscape · 1:1 square · 4:5 portrait · custom.
- **Tujuan**: awareness · education · entertainment · engagement · conversion · lead generation · brand building.
- **Struktur cerita** (diusulkan di sini, difinalkan di Stage 4) dan **arah suara** (narator tunggal vs multi-voice).

## 3. Logika rekomendasi

1. Platform dari riset (di mana audiens & format kompetitor terkuat) → aspek & batas durasi dari `config/platforms.json`.
2. Durasi = waktu minimum yang dibutuhkan payoff konsep, dalam sweet spot platform. Short-form: utamakan 30–60 detik; konten naratif kompleks 60–90 detik; long-form hanya bila riset menunjukkan audiens mencari kedalaman.
3. Multi-platform → master 9:16 1080×1920 ≤60 detik (aman untuk Shorts/TikTok/Reels/FB Reels) + catatan versi 16:9 bila perlu.
4. Gaya narasi = gabungan jenis konten + persona (mis. fabel untuk keluarga → F + I, atau J bila anak kecil).
5. Anggaran kata: `cf_duration.py budget --seconds <durasi> --lang <bahasa> --style <gaya>`.
6. Periksa kelayakan dengan tool yang tersedia (mis. multi-voice butuh lebih banyak sesi TTS; animasi karakter butuh aset per pose).

## 4. Presentasi (satu blok)

```
## Arahan kreatif — konfigurasi yang saya rekomendasikan

| Parameter | Rekomendasi | Alasan singkat |
|---|---|---|
| Gaya narasi | F + I (jenaka + dialog) | fabel dengan 2 karakter kontras |
| Target audiens | Keluarga (anak 5–10 + orang tua) | persona riset |
| Platform | Multi: Shorts, TikTok, Reels | format kompetitor dominan |
| Durasi | 60 detik (±125 kata) | cukup untuk setup–twist–moral |
| Format | 9:16 1080×1920 | semua platform short-form |
| Tujuan | Entertainment + edukasi moral | … |
| Struktur | Setup → Conflict → Climax → Resolution | … |
| Suara | Narator hangat + 2 suara karakter | … |

Balas **"Gunakan rekomendasi"**, atau sebut parameter yang ingin diubah (mis. "durasi 45 detik, gaya C").
Opsi gaya lain: A … M (lihat daftar singkat).
```

Tampilkan daftar singkat opsi (satu baris per kode) agar pengguna bisa memilih tanpa membuka file lain.

## 5. Simpan

```
cf_project.py set P decisions.narrative_style='["F","I"]' decisions.audience='"Keluarga"' \
  decisions.platforms='["youtube_shorts","tiktok","instagram_reels"]' decisions.duration_s=60 \
  decisions.aspect_ratio='"9:16"' decisions.goal='"entertainment"' decisions.story_structure='"Setup → Conflict → Climax → Resolution"'
cf_project.py approve P creative_config
```
