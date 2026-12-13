# Stage 16 — Social Media SEO & Publishing Engine

Semua metadata berbasis riset keyword nyata dari Stage 1 (autocomplete, PAA, judul kompetitor, tag yang teramati). Jangan mengarang volume pencarian.

## 1. Isi publishing kit (`11_publishing/seo.json` → skema `schemas/seo.schema.json`)

| Elemen | Aturan |
|---|---|
| `primary_keyword`, `secondary_keywords` | dari riset; catat sumbernya di research report |
| **Judul** (3 opsi per platform berjudul) | keyword utama di depan bila natural; spesifik; ≤60–70 karakter tampil penuh (YouTube batas 100); tanpa clickbait palsu; variasi sudut (rasa ingin tahu, manfaat, angka/format) |
| **Deskripsi** (YouTube) | 1–2 kalimat pertama memuat keyword & janji video (tampil di cuplikan); ringkasan; kredit/sumber; disclosure; 3–5 hashtag di akhir |
| **Caption** (TikTok/Reels/FB) | hook di baris pertama, nilai/konteks, ajakan diskusi yang relevan; keyword alami |
| **Hashtag** | 3–5 relevan: campuran spesifik topik + niche + 1 lebih luas; tanpa spasi/tanda baca; tidak spam |
| **Tags** (YouTube) | keyword & variasi ejaan, total ≤500 karakter, tanpa `< >` |
| **Chapters** (long-form) | mulai `0:00`, ≥3 bagian, tiap bagian ≥10 detik, judul deskriptif — dari storyboard yang sudah disinkronkan |
| **Komentar tersemat** | pertanyaan yang memicu diskusi bermakna atau tautan sumber |
| **Catatan posting** | format/aspek per platform, cover, setelan audiens (mis. "made for kids"), musik berlisensi platform, waktu unggah = saran umum (jangan klaim "jam terbaik" tanpa data akun pengguna) |
| **AI disclosure** | kapan label AI/sintetis wajib (lihat §3) |

## 2. Batas platform

`config/platforms.json` menyimpan batas yang dikenal (judul, caption, hashtag, durasi, safe zone) beserta tingkat keyakinan (`confidence`) dan tanggal tinjauan (`last_reviewed`). Batas platform sering berubah: bila ada web search, cek ulang angka yang `confidence: low/medium` sebelum publish dan sebutkan bahwa batas bisa berubah.

Validasi & render kit:
```
cf_seo.py 11_publishing/seo.json --out 11_publishing/publishing_kit.md
```
Exit 2 bila ada error (melebihi batas, hashtag tidak valid, chapter salah). Perbaiki, lalu ulangi.

## 3. Pengungkapan AI

- Konten **realistis** yang dibuat/diubah AI (orang nyata, peristiwa nyata, tempat nyata yang tampak asli, suara orang sungguhan) → umumnya **wajib** label di YouTube/TikTok/Meta.
- Animasi/ilustrasi yang jelas tidak realistis biasanya tidak wajib, tetapi transparansi tetap disarankan (mis. "Visual dibuat dengan bantuan AI").
- Suara sintetis yang meniru orang nyata → wajib izin orang tersebut + label.
- Ikuti teks terbaru di `platforms.json → ai_disclosure` dan pusat bantuan platform.

## 4. Konten anak

Jika target anak-anak: setelan "made for kids" di YouTube (COPPA) membatasi fitur (komentar, notifikasi, iklan personal); hindari CTA yang mengumpulkan data anak; konten aman & tidak menakutkan berlebihan.

## 5. Multi-platform

Satu master video, metadata disesuaikan per platform (bahasa caption, panjang, hashtag, cover). Jangan copy-paste deskripsi YouTube ke TikTok.

## 6. Publikasi langsung

Unggah/jadwalkan hanya jika connector/tool publikasi tersedia **dan** pengguna menyetujui secara eksplisit (tindakan eksternal & publik). Default: serahkan `publishing_kit.md` siap salin.
