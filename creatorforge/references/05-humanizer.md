# Stage 5 — Humanizer Engine

Tujuan: narasi yang terdengar seperti kreator manusia berpengalaman yang memahami audiensnya — natural, autentik, nyaman didengar.

**Bukan** tujuan: mengelabui AI detector. Jangan pernah mengklaim narasi "lolos AI detector" atau "100% human".

Jika ada skill humanizer lain yang terpasang dan kompatibel, boleh dipakai sebagai pass tambahan setelah Pass 5 — periksa dulu ketersediaannya, jangan berasumsi.

## Alur kerja

1. Simpan draf → jalankan `python3 SKILL_DIR/scripts/cf_humanize_lint.py draft.md --lang <id|en> --out 03_script/humanizer_report.md`.
2. Kerjakan Pass 1–6 di bawah (lint hanya penunjuk; telinga Anda hakimnya).
3. Jalankan lint lagi; target: 0 temuan *high*, temuan *medium* hanya yang memang disengaja.
4. Pass 6 (akurasi) selalu terakhir.

## Pass 1 — Natural language

Hapus bahasa yang terlalu formal, mekanis, generik, atau seperti template AI. Contoh ungkapan yang sering jadi formula (boleh dipakai jika benar-benar natural, bukan pola berulang):

- Tahukah kamu bahwa… · Di balik semua itu… · Di tengah kehidupan yang serba cepat…
- Bukan hanya sekadar… · Lebih dari sekadar… · Mari kita telusuri…
- Sebuah perjalanan yang luar biasa… · Ternyata jawabannya sangat mengejutkan…
- Pada akhirnya kita menyadari bahwa… · Tidak dapat dipungkiri… · Seiring berjalannya waktu…
- Penanda bahasa tulis: *merupakan, tersebut, adapun, yakni, dalam rangka, oleh karena itu*.

Daftar lengkap (ID & EN) ada di `config/humanizer_patterns.json`.

| Sebelum | Sesudah |
|---|---|
| Tahukah kamu bahwa madu merupakan makanan yang tidak dapat basi? | Madu bisa awet ribuan tahun. Serius. |
| Mari kita telusuri perjalanan luar biasa sang kancil. | Kancil punya masalah: dia lapar, dan timunnya ada di seberang sungai. |

## Pass 2 — Spoken language

- Variasikan panjang kalimat (lint mengukur koefisien variasi; terlalu seragam = monoton).
- Tambahkan jeda alami (titik, elipsis), pertanyaan spontan yang wajar, penekanan yang tidak berlebihan.
- Transisi lisan: "Nah," "Masalahnya," "Terus?" — secukupnya, jangan jadi tic.
- Bahasa sehari-hari sesuai persona. Slang hanya bila audiens memakainya; jangan memaksa ("gaes", "anjay") untuk audiens keluarga/profesional.
- Pecah kalimat >24 kata (bahasa Indonesia) yang sulit diucapkan dalam satu napas.

## Pass 3 — Emotional authenticity

- Emosi berkembang: tenang → penasaran → tegang → lega/lucu. Jangan semua kalimat dramatis (lint memperingatkan bila terlalu banyak "!").
- Detail konkret (bunyi, warna, angka nyata, tindakan kecil) membuat cerita hidup.
- Biarkan kontras: kalimat datar sebelum punchline membuat punchline lebih kena.

## Pass 4 — Story rhythm

Baca ulang dari perspektif narator profesional (idealnya bacakan keras, catat di mana tersandung):
- Mudah diucapkan? Ada rangkaian konsonan/kata mirip yang membuat lidah tersandung?
- Tidak berbelit? Informasi baru di akhir kalimat (posisi tekanan alami)?
- Ritme bergelombang: pendek–panjang–pendek. Beri "beat" sebelum reveal.

## Pass 5 — Anti-generic review

Hapus: repetisi (lint menandai pembuka kalimat & frasa 3-kata berulang), filler (*sebenarnya, pada dasarnya, tentunya*), metafora berlebihan, kesimpulan klise, pola simetris berlebihan ("A, B, dan C" berkali-kali; "bukan X, tapi Y" berkali-kali), kalimat yang tidak memberi informasi baru.

Jika narasi masih terdengar seperti **artikel yang dibacakan**, tulis ulang menjadi percakapan atau cerita: mulai dari kejadian, bukan definisi.

## Pass 6 — Final accuracy

Bandingkan versi akhir dengan draf dan riset:
- Makna, fakta, angka, nama, urutan kejadian, motivasi karakter, dan tujuan konten **tidak berubah**.
- Durasi masih sesuai target (`cf_duration.py estimate --target`).
- Tidak ada klaim baru tanpa sumber yang terselip saat menyunting.

## Output

- `03_script/script_clean.md` (hasil humanize; tanpa audio tag)
- `03_script/humanizer_report.md` (opsional untuk pengguna; berguna di QA)
