# Stage 17 — Quality Assurance Engine

QA dilakukan sebelum menyatakan apa pun "siap". Hasil QA dilaporkan apa adanya.

## 1. Jalankan

```
cf_validate.py --project P          # skema + konsistensi lintas file
cf_qa.py P                          # laporan lengkap → 12_qa/qa_report.md (+ .json)
```

Status: **PASS** · **WARN** (boleh lanjut dengan penjelasan) · **FAIL** (harus diperbaiki) · **MANUAL** (harus dicek manusia) · **SKIP** (belum ada/tidak relevan).

## 2. Cakupan otomatis

| Area | Pemeriksaan |
|---|---|
| Riset | sumber & tanggal tercantum; label data dipakai |
| Naskah | durasi estimasi vs target; humanizer lint; clean script bebas tag |
| Voice | skrip ElevenLabs valid untuk model (tag, kepadatan, label, batas karakter); voice notes ada |
| Visual | style bible & character bible ada; semua aset punya prompt; file tersedia; tidak ada placeholder (FAIL bila video final sudah dirender dengan placeholder) |
| Storyboard | skema, kontinuitas scene, layer ada di manifest, aspect vs proyek, durasi vs target/platform, VO vs storyboard |
| Sinkronisasi | timing berasal dari audio asli (bukan estimasi) |
| Audio | loudness VO terbaca |
| Video | resolusi, H.264 yuv420p, ada audio, durasi = timeline, loudness final ≈ target, durasi ≤ batas platform |
| Subtitle | CPS, panjang baris, overlap, tag yang lolos |
| Thumbnail | ada |
| SEO | batas & format platform |

## 3. Pemeriksaan manual (wajib disampaikan ke pengguna)

Faktual & sumber · tidak ada kutipan/testimoni/data karangan · narasi dibaca keras · audio didengar penuh (salah ucap, tag terbaca, artefak, label terbaca) · konsistensi karakter · tidak ada anggota tubuh terpotong/teks rusak/artefak AI · placeholder diganti · sinkron gerak & beat · safe zone · lisensi musik/SFX/font/gambar · tidak menyesatkan · label AI.

Lakukan sendiri yang bisa dilakukan (mis. melihat contact sheet dengan membaca gambarnya, membaca ulang naskah vs riset) dan laporkan temuannya; sisanya serahkan sebagai checklist.

## 4. Perbaikan

Urutkan: FAIL dulu → WARN yang memengaruhi penonton → kosmetik. Setelah perbaikan, jalankan ulang QA. Bila perbaikan memerlukan keputusan kreatif (memotong naskah, mengganti gaya), tawarkan opsi A/B/C.

## 5. Laporan ke pengguna

```
QA: 18 PASS · 3 WARN · 0 FAIL · 12 MANUAL
WARN: loudness final −15,8 LUFS (target −14 ±1,5) → akan dinormalkan ulang? ...
MANUAL: (daftar singkat yang perlu Anda cek)
```
Jangan menyatakan "siap publish" bila ada FAIL, placeholder, atau audio estimasi. Sebutkan dengan jujur apa yang tidak bisa diverifikasi otomatis.

## 6. Stage 18 — Delivery

`cf_package.py P --out deliverables/<slug>_<tanggal>.zip` → ZIP berisi semua output + `README.md` (isi & cara pakai) + `MANIFEST.md` (daftar file + SHA-256). File besar sementara (tmp, .bak) dikecualikan. Ringkas di chat: apa yang selesai, apa yang masih placeholder/menunggu, langkah berikutnya.
