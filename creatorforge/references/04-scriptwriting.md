# Stage 4 — Advanced Storytelling & Scriptwriting Engine

Narasi ditulis **untuk didengar**, bukan dibaca. Penonton tidak bisa "membaca ulang" kalimat yang terlewat; setiap kalimat harus jelas sekali dengar.

## 1. Pilih struktur sesuai jenis konten

| Struktur | Cocok untuk | Kerangka 60 detik (perkiraan) |
|---|---|---|
| Hook → Context → Discovery → Payoff | fakta unik, sains, sejarah | 0–3 / 3–12 / 12–50 / 50–60 |
| Hook → Problem → Explanation → Solution | tutorial, tips, produk | 0–3 / 3–15 / 15–45 / 45–60 |
| Curiosity → Build-up → Revelation | misteri, mitos vs fakta | 0–5 / 5–45 / 45–60 |
| Setup → Conflict → Climax → Resolution | fabel, fiksi, drama | 0–10 / 10–35 / 35–50 / 50–60 |
| Before → After → Bridge | transformasi, promosi | 0–15 / 15–30 / 30–60 |
| Question → Exploration → Answer | edukasi, Q&A | 0–5 / 5–45 / 45–60 |
| Open loop → Escalation → Payoff | listicle, countdown | 0–5 / 5–50 (naik bertahap) / 50–60 |
| Character → Goal → Obstacle → Resolution | kisah tokoh, POV | 0–8 / 8–20 / 20–45 / 45–60 |

Jangan memaksakan satu formula untuk semua konten. Simpan struktur yang dipilih di `decisions.story_structure`.

## 2. Hook (0–3 detik)

Hook harus menciptakan rasa ingin tahu **tanpa** menjanjikan sesuatu yang tidak ditepati.

Pola hook yang kuat:
- **Kontras**: "Kancil itu kecil. Tapi coba lihat sungainya… penuh buaya lapar."
- **Pernyataan yang menantang anggapan**: "Kita diajari kancil itu cerdik. Padahal dia bohong."
- **Pertanyaan spesifik** (bukan "Tahukah kamu…"): "Kenapa madu nggak pernah basi?"
- **Angka/taruhan konkret** (hanya bila benar & bersumber)
- **In medias res**: mulai di tengah aksi
- **Visual hook**: kalimat yang langsung terlihat di layar

Hindari: clickbait palsu, pembuka template ("Halo guys, balik lagi…", "Tahukah kamu bahwa…"), salam panjang, pengumuman topik tanpa ketegangan.

## 3. Membangun retensi

- **Open loop**: ajukan pertanyaan yang baru dijawab di akhir; tutup semua loop.
- **Eskalasi**: setiap beat menaikkan taruhan atau menambah informasi baru.
- **Pattern interrupt** tiap 5–8 detik: kejutan, perubahan ritme, sudut baru, dialog, angka, humor.
- **Konflik**: siapa ingin apa, apa yang menghalangi.
- **Spesifik > umum**: "lima buaya berbaris" lebih hidup daripada "banyak buaya".
- **Payoff memuaskan**: jawaban jelas, twist yang masuk akal, atau insight yang bisa dibawa pulang.
- **CTA hanya jika relevan** dan diberi alasan ("Simpan buat dongeng malam ini"), bukan "like-subscribe" template.

## 4. Menulis untuk telinga

- Satu ide per kalimat. Kalimat rata-rata 8–14 kata; variasikan dengan kalimat 2–4 kata untuk penekanan.
- Subjek dekat dengan predikat; hindari anak kalimat bertumpuk.
- Tulis angka, satuan, dan singkatan sebagaimana diucapkan ("dua ribu dua puluh enam", "A-I", "lima puluh persen").
- Hindari homofon/kata yang ambigu saat didengar tanpa teks.
- Gunakan "kamu/kita" (atau "Anda" untuk audiens formal) secara konsisten.
- Beri ruang napas: titik, koma, dan elipsis adalah alat timing.

## 5. Panjang & durasi

1. Anggaran kata dari Stage 3 (`cf_duration.py budget`). Referensi awal bahasa Indonesia **120–160 kata/menit**; sesuaikan gaya (anak ±110, tenang ±120, energik ±160+), kompleksitas kata, dan jeda dramatis.
2. Setelah draf: `cf_duration.py estimate draft.md --lang id --style <gaya> --target <detik>` → sesuaikan kata ±.
3. Estimasi ≠ final. Audio asli di Stage 12 adalah jam utama.

## 6. Fakta & fiksi

- **Konten faktual**: setiap klaim harus ada di riset Stage 1 dengan sumber. Klaim tanpa sumber → hapus, atau ubah jadi bahasa hati-hati ("menurut beberapa catatan…") bila tetap penting dan beri label. Cek ulang angka, nama, tanggal, ejaan.
- **Fiksi/fabel**: jaga konsistensi dunia cerita, motivasi karakter, aturan dunia, dan nama. Pesan moral muncul dari peristiwa, bukan ceramah.
- **Dilarang**: kutipan karangan yang diatribusikan ke orang nyata, testimoni palsu, pengalaman pribadi fiktif yang disajikan sebagai nyata, statistik palsu.

## 7. Format draf

Tulis draf dengan penanda beat agar mudah dipetakan ke storyboard:

```
[HOOK]
Kancil itu kecil. Tapi coba lihat sungainya... penuh buaya lapar.

[SETUP]
Di seberang, pohon timun lagi berbuah ranum. Masalahnya, nggak ada jembatan.
---
[CONFLICT]
KANCIL: Buaya! Kamu tahu nggak? ...
```

`---` = pemisah scene yang dihormati `cf_storyboard.py skeleton`. Label beat `[HOOK]` dll. dihapus di Clean Script final (Stage 6) — jangan biarkan terbaca TTS.

Draf **selalu** melewati Humanizer (Stage 5) sebelum ditunjukkan ke pengguna.
