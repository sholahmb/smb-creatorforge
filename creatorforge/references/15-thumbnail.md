# Stage 15 — Thumbnail Generator

Thumbnail/cover menjanjikan satu hal yang jelas — dan video harus menepatinya.

## 1. Prinsip

- **Satu ide, satu emosi**: wajah/ekspresi karakter yang kuat + satu objek/konflik.
- **≤5 kata** (lebih sedikit lebih baik), terbaca di ukuran kecil (uji di lebar ±160 px).
- **Kontras tinggi**: subjek terang di latar gelap atau sebaliknya; outline teks tebal.
- **Tidak mengulang judul**: thumbnail melengkapi judul, bukan duplikasi.
- **Jujur**: tidak menampilkan adegan/klaim yang tidak ada di video (clickbait palsu merusak retensi & kepercayaan; beberapa platform menindak).
- **Konsisten** dengan Visual Style Bible (palet, karakter, tipografi) → pengenal seri.

## 2. Ukuran (`config/defaults.json → thumbnail.sizes`)

| Preset | Ukuran | Catatan |
|---|---|---|
| `youtube` | 1280×720 | ≤2 MB (batas umum YouTube); hindari elemen penting di kanan bawah (cap waktu) |
| `shorts_cover` / `reels_cover` | 1080×1920 | teks di tengah (grid profil memotong 9:16 menjadi ±3:4 atau 1:1 di tengah) |
| `square` | 1080×1080 | grid/feed |
| `feed_4x5` | 1080×1350 | feed Instagram/Facebook |

Pilihan cover di TikTok/Reels/Shorts sering diambil dari frame video; sediakan juga frame yang bagus (mis. hook) dan cover terpisah bila platform mendukung unggah cover.

## 3. Alur

1. Usulkan 2–3 konsep thumbnail (teks + ekspresi + komposisi), tandai rekomendasi.
2. Aset: background bersih (bisa dari aset video atau aset khusus `THUMB_*`) + cutout karakter transparan berekspresi kuat (sering perlu ekspresi khusus thumbnail: lebih ekstrem).
3. Susun:
```
cf_thumbnail.py make --bg <bg.png> --cutout <char.png> --text "Buaya *DITIPU* Kancil?" --preset youtube --variants 3 --outdir 10_thumbnail [--sub "Dongeng 60 detik"] [--accent "#FFD400"] [--guides]
```
   `*kata*` = kata yang di-highlight dengan warna aksen. Varian: subjek kiri/kanan/tengah untuk A/B test.
4. Periksa: `cf_thumbnail.py check 10_thumbnail/thumbnail_A.png --preset youtube` (ukuran, rasio, ukuran file) dan **lihat gambarnya** (termasuk versi kecil).
5. Bila image generation tersedia & disetujui: generate komposisi thumbnail utuh (tanpa teks), lalu tambahkan teks dengan `cf_thumbnail.py` (generator sering salah mengeja teks).

## 4. A/B test

Siapkan 2–3 varian yang berbeda secara bermakna (ekspresi, teks, komposisi) — bukan sekadar warna. Gunakan fitur test bawaan platform bila tersedia; jangan menjanjikan hasil CTR.
