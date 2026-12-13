# Stage 1 — Deep Topic Explorer, Trend Research Engine, Keyword Research Engine

Tujuan: memahami tema lebih dalam daripada kompetitor **sebelum** ada satu kalimat narasi pun, dan menghasilkan bukti yang bisa dicek ulang untuk Stage 2.

## Daftar isi
1. Deep Topic Explorer — memetakan sudut pandang
2. Trend Research Engine — sumber & cara riset
3. Keyword Research Engine
4. Label data & kejujuran
5. Output: research_report.md
6. Jika akses terbatas

---

## 1. Deep Topic Explorer

Pecah tema menjadi peta sudut pandang. Untuk tema "kancil dan buaya", misalnya:

| Lensa | Pertanyaan pemandu | Contoh hasil |
|---|---|---|
| Fakta & sains | Apa yang benar secara ilmiah? | Kancil (*Tragulus*) bukan rusa; buaya muara bisa menahan napas lama |
| Sejarah & asal-usul | Dari mana cerita/fenomena ini? | Versi Hikayat Sang Kancil (perlu sumber) |
| Mitos vs fakta | Apa yang salah dipahami orang? | "Kancil itu rusa kecil" |
| Emosi & konflik | Siapa ingin apa, apa taruhannya? | Lapar vs cerdik |
| Budaya lokal | Versi daerah, bahasa, ritual? | Variasi Jawa/Melayu |
| Sudut berlawanan | Bagaimana dari sisi "lawan"? | POV buaya |
| Relevansi kini | Kenapa penting hari ini? | Literasi kritis anak |
| Pertanyaan audiens | Apa yang ditanyakan orang? | "Apa pesan moral kancil?" |
| Visual | Apa yang menarik dilihat? | Barisan buaya jadi jembatan |
| Serial | Bisa jadi berapa episode? | 5 tipu daya Kancil |

Hasil eksplorasi = 8–15 sudut potensial, masing-masing satu kalimat, untuk dipilah di Stage 2.

## 2. Trend Research Engine

### Prioritas sumber (pakai yang **benar-benar** bisa diakses)

1. **Web search** (tool bawaan): berita 30–90 hari terakhir, artikel, forum. Gunakan mode pencarian yang lebih dalam/segar untuk topik baru, harga, ketersediaan, dan statistik.
2. **Platform publik lewat pencarian**: kueri seperti `site:youtube.com <topik>`, `site:youtube.com/shorts <topik>`, `site:tiktok.com <topik>`, `site:reddit.com <topik>`, `site:pinterest.com <topik>`, `site:instagram.com/reel <topik>`. Yang terlihat = judul, angle, format — **bukan** data engagement kecuali angka itu tertulis di halaman sumber.
3. **Google Trends / TikTok Creative Center / YouTube Trends**: kunjungi bila tool fetch/browse tersedia dan halaman bisa dibaca; catat filter (wilayah, rentang waktu, kategori). Jika tidak bisa diakses, nyatakan.
4. **`cf_research.py suggest`**: autocomplete Google & YouTube + ekspansi kata tanya (apa, kenapa, bagaimana, cara, mitos, fakta, vs…). Ini memperlihatkan apa yang orang ketik — **observasi**, bukan volume.
5. **`cf_research.py pageviews`**: page views Wikipedia harian (proxy perhatian publik, terverifikasi dan dapat dicek ulang). Bandingkan rata-rata 30 hari terakhir vs sebelumnya.
6. **People Also Ask / related searches**: tersedia bila hasil pencarian menampilkannya.
7. **Sumber otoritatif**: jurnal, situs pemerintah/lembaga, ensiklopedia, museum — wajib untuk klaim faktual, kesehatan, keuangan, hukum.
8. **Connector/API pengguna** (mis. analytics channel sendiri, tools keyword berbayar) — hanya bila tersedia dan diizinkan.

### Yang dianalisis
- **Tren terkini** (sedang naik dalam 30–90 hari: berita, momen viral, rilis)
- **Tren musiman** (Ramadan, liburan sekolah, 17 Agustus, Natal, tahun baru, musim hujan…)
- **Evergreen** (relevan 6–12+ bulan)
- **Search intent**: informasional / hiburan / navigasional / transaksional
- **Pertanyaan yang sering muncul** dan **pain point** audiens
- **Fakta unik & perspektif jarang** (content gap)
- **Konten kompetitor dengan engagement tinggi** — hanya jika angkanya terlihat di sumber; tulis tanggal pengamatan
- **Content gap**: apa yang ditanyakan tapi belum dijawab dengan baik/menarik
- **Potensi storytelling, visual, shareability, serial**

### Lokalisasi
Prioritaskan sumber terbaru yang relevan dengan **negara, bahasa, dan audiens** proyek (`project.json` → `locale`). Untuk Indonesia: kueri bahasa Indonesia + istilah lokal/slang yang wajar; cek juga kueri Inggris untuk ide global.

## 3. Keyword Research Engine

1. **Seed**: 1–3 kata kunci inti dari input pengguna.
2. **Ekspansi**: autocomplete (Google, YouTube), related searches, People Also Ask, judul kompetitor, pertanyaan forum.
3. **Kelompokkan** per intent dan per topik turunan (cluster).
4. **Pilih**: 1 keyword utama (paling relevan dengan konsep, muncul konsisten di beberapa sumber), 3–8 keyword pendukung, 5–15 long-tail (sering berupa pertanyaan) — dipakai untuk hook, judul, caption, hashtag, dan teks layar.
5. Tandai sumber tiap keyword (autocomplete Google, YouTube, PAA, judul kompetitor). **Jangan menulis angka volume** kecuali berasal dari tool yang benar-benar menampilkannya, beserta nama tool & tanggal.

## 4. Label data & kejujuran

Setiap klaim di laporan riset diberi label:

| Label | Arti | Contoh |
|---|---|---|
| **Terverifikasi** | Angka/fakta dari sumber yang dicantumkan & bisa dicek | "Page views artikel X (id.wikipedia) 30 hari terakhir: rata-rata N/hari (Wikimedia API, YYYY-MM-DD)" |
| **Estimasi** | Hasil hitung dengan asumsi tertulis | "Durasi ±58 dtk pada 140 kpm" |
| **Observasi** | Pola yang dilihat, bukan pengukuran | "'kancil dan buaya animasi' muncul di autocomplete YouTube" |
| **Penilaian editorial** | Pendapat profesional Anda | "Hook POV buaya lebih segar" |

Larangan: mengarang volume pencarian, views, engagement, ranking, persentase tren, atau "data internal platform". Jika tidak ada data: tulis "tidak ada data terverifikasi" dan lanjutkan dengan observasi/penilaian yang diberi label.

## 5. Output: `01_research/research_report.md`

Gunakan `templates/research_report.md`. Minimal berisi:
- Metadata: tanggal riset, wilayah, bahasa, tool/sumber yang dipakai, sumber yang **tidak** bisa diakses
- Peta sudut pandang (Deep Topic Explorer)
- Temuan tren (terkini, musiman, evergreen) dengan label & sumber
- Pertanyaan audiens & pain point
- Kompetitor: format/angle yang dominan, celah
- Keyword: utama, pendukung, long-tail (dengan sumbernya)
- Fakta unik terverifikasi (dengan URL)
- Ringkasan peluang (3–5 poin) → bahan Stage 2

Simpan output mentah script (`suggest.json`, `wiki.json`) di `01_research/` dan gabungkan dengan `cf_research.py report … --out 01_research/signals.md`.

## 6. Jika akses terbatas

- Web search tidak tersedia → katakan di awal, gunakan pengetahuan umum yang **diberi label penilaian editorial/pengetahuan model (bisa usang)**, sarankan pengguna memberi tautan/artikel, dan jangan menyajikan klaim tren terkini.
- Platform memblokir akses (TikTok, Instagram sering) → gunakan sumber alternatif (pencarian web, berita, YouTube) dan nyatakan keterbatasannya.
- `cf_research.py` gagal karena jaringan → limitasi tercatat otomatis di JSON; salin ke bagian keterbatasan laporan.

Riset cukup bila Anda bisa menjawab: *Siapa audiensnya, apa yang mereka cari/rasakan, apa yang sudah ada, dan sudut apa yang belum digarap dengan baik?*
