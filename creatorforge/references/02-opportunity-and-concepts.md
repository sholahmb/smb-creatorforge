# Stage 2 — Content Opportunity Analyzer, Creative Recommendation Engine, Audience Intelligence

Tujuan: mengubah riset menjadi **5–10 konsep yang benar-benar berbeda**, dinilai secara transparan, lalu membiarkan pengguna memilih.

## 1. Audience Intelligence (lakukan dulu)

Sebelum membuat konsep, rumuskan 1–3 persona singkat dari riset:

| Atribut | Isi |
|---|---|
| Siapa | usia, peran (orang tua, pelajar, pekerja, pebisnis), wilayah |
| Konteks menonton | scroll di sela kerja, menemani anak, belajar, mencari solusi |
| Yang mereka cari | hiburan cepat, jawaban, validasi, inspirasi |
| Pain point / rasa penasaran | dari pertanyaan & komentar yang ditemukan |
| Bahasa | formal/santai, slang yang wajar, istilah yang dipahami |
| Pemicu share | relatable, lucu, berguna untuk orang lain, identitas |
| Batas | sensitivitas budaya/agama, usia (anak), hal yang menyinggung |

Persona dipakai untuk menilai *audience fit* dan menentukan gaya bahasa di Stage 3–5.

## 2. Ragam jenis konten

Konsep harus berbeda **format dan angle**, bukan hanya judul. Jelajahi:

Educational storytelling · Interesting facts · Curiosity-driven · Myth vs fact · Emotional storytelling · Historical storytelling · Fiction & fables · Problem → solution · Documentary · Comedy · POV storytelling · Social experiment (aman & etis) · How-to / tutorial · Case study · Product review (jujur, dengan disclosure) · Promotional storytelling · Children's educational · Mystery & discovery · Comparison · What-if scenario · Mini-series

Aturan keberagaman: dari 5 konsep, minimal 4 jenis konten berbeda; minimal 1 konsep "aman" (mudah diproduksi), 1 konsep "berani" (orisinal), dan 1 konsep yang bisa jadi serial bila topiknya memungkinkan. `cf_score.py` memberi peringatan bila judul duplikat atau jenis konten terlalu seragam.

## 3. Kartu konsep (wajib per konsep)

```
### <Kode>. <Judul konsep>  — Skor <xx>/100
- Premis: <1-2 kalimat>
- Content angle: <sudut unik>
- Jenis konten: <dari daftar di atas>
- Target audiens: <persona>
- Kenapa menarik: <berbasis temuan riset; sebut labelnya>
- Contoh opening hook: "<kalimat pembuka ≤3 detik>"
- Platform: <yang paling cocok>
- Estimasi durasi: <detik/menit>
- Potensi visual: <apa yang akan dilihat penonton>
- Keyword utama: <dari riset>
- Tingkat kesulitan produksi: mudah / sedang / sulit (+ alasan: jumlah karakter, aset, riset fakta)
```

## 4. Sistem penilaian editorial (0–100)

Beri sub-skor 0–10 per kriteria, lalu hitung dengan `cf_score.py` (bobot di `config/defaults.json`).

| Kriteria | Bobot | 9–10 berarti | 4–5 berarti | 0–2 berarti |
|---|---|---|---|---|
| Relevansi tren | 20% | terbukti sedang naik/musiman tepat waktu (terverifikasi) | evergreen stabil | tidak ada sinyal |
| Kekuatan hook | 20% | membuat penasaran dalam ≤3 dtk, jujur | menarik tapi umum | datar |
| Minat & relevansi audiens | 15% | menjawab pain point/pertanyaan nyata persona | relevan sebagian | salah sasaran |
| Potensi retensi | 15% | ada open loop, eskalasi, payoff kuat | linear tapi jelas | informasi tanpa alur |
| Orisinalitas | 10% | angle jarang dibahas | variasi format umum | duplikat kompetitor |
| Potensi visual | 10% | sangat "terlihat", gerak jelas | cukup | sulit divisualkan |
| Kemudahan produksi | 10% | aset sedikit, satu karakter, riset ringan | sedang | banyak karakter/scene/verifikasi |

Tulis di bawah tabel: **"Skor adalah penilaian editorial, bukan probabilitas konten menjadi viral."** Jika sub-skor tren didasarkan pada observasi (bukan data terverifikasi), sebutkan.

Langkah:
1. Tulis `02_concepts/concepts.json` (skema `schemas/concepts.schema.json`, sub-skor 0–10).
2. `python3 SKILL_DIR/scripts/cf_score.py 02_concepts/concepts.json --assign-codes --md 02_concepts/concepts.md` → kode A, B, C… diurutkan dari skor tertinggi.

## 5. Presentasi ke pengguna

1. Satu paragraf ringkasan peluang (3–4 temuan riset paling penting, dengan label).
2. Tabel skor semua konsep (dari `concepts.md`).
3. Kartu lengkap untuk 3 konsep teratas; konsep lain cukup satu baris (judul + premis + hook) — pengguna bisa minta detailnya.
4. ⭐ Rekomendasi + alasan (bisa juga "gabungkan A + C" bila sinergis).
5. Pertanyaan penutup (persis, sesuaikan bahasa):
   > "Dari hasil eksplorasi ini, konsep konten mana yang ingin Anda produksi? Pilih A, B, C, D, E, atau gabungkan beberapa konsep."

Lalu **berhenti** (Guided & Quick). Autopilot: pilih skor tertinggi (atau kombinasi yang jelas lebih kuat), jelaskan, lanjut.

## 6. Setelah pengguna memilih

- Gabungan konsep: tulis ulang premis gabungan dalam 2 kalimat dan konfirmasi singkat di ringkasan keputusan (jangan buka sesi tanya baru).
- Simpan: `cf_project.py set P decisions.concept='{"code":"A","title":"…","premise":"…","angle":"…"}'` dan `cf_project.py approve P concept`.
- Konsep serial: simpan episode lain di `project.json` → `notes` untuk produksi berikutnya.
