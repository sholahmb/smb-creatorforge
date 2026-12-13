# Stage 7 — Art Direction Engine

Setelah naskah disetujui: pilih 3–5 gaya yang paling relevan (jangan tampilkan seluruh library), jelaskan keunggulan dan konsekuensi produksinya, beri satu rekomendasi, lalu tulis **Visual Style Bible** untuk gaya terpilih. Semua aset berikutnya mengikuti bible ini.

## Daftar isi
1. Cara memilih 3–5 gaya
2. Library 26 gaya (tabel)
3. Style anchor prompt per gaya
4. Format opsi untuk pengguna
5. Visual Style Bible
6. Gambar referensi dari pengguna

## 1. Cara memilih

Pertimbangkan, berurutan:
1. **Tujuan & audiens** — anak/keluarga → hangat, bentuk sederhana; edukasi sains → jelas, diagramatis; dokumenter → realis.
2. **Gaya narasi & emosi** (Stage 3) — horor/misteri butuh kontras gelap; komedi butuh ekspresi besar.
3. **Kebutuhan gerak** — renderer CreatorForge bekerja dengan **layer diam + gerak 2.5D** (kamera, parallax, slide/pop, idle). Gaya yang "berbasis layer" (paper cut-out, flat vector, storybook, collage) terlihat paling natural; gaya yang menuntut animasi frame-by-frame (2D cartoon penuh, clay/stop motion asli) butuh tool tambahan atau ditiru dengan pose diam + gerak sederhana.
4. **Konsistensi AI** — gaya dengan bentuk sederhana & palet terbatas lebih mudah konsisten antar-generate daripada fotorealistik atau anime detail.
5. **Jumlah aset & waktu** — gaya sederhana = lebih cepat; realisme sinematik = lebih banyak iterasi.
6. **Kecocokan platform** — layar kecil 9:16 butuh siluet jelas & kontras tinggi.

## 2. Library 26 gaya

Kolom: **Layer** = seberapa mudah dipecah menjadi layer transparan untuk parallax (●●● mudah). **Konsisten** = kemudahan menjaga karakter konsisten dengan image generator. **Gerak** = cocok dengan gerak 2.5D renderer.

| # | Gaya | Paling cocok untuk | Keunggulan | Konsekuensi produksi | Layer | Konsisten | Gerak |
|---|---|---|---|---|---|---|---|
| 1 | Paper Cut-Out Art | dongeng, budaya lokal, anak | tekstur kertas hangat, ramah layer, gerak "boneka kertas" terasa disengaja | perlu bayangan antar-lapis konsisten; tepi potongan harus seragam | ●●● | ●●○ | ●●● |
| 2 | Pop-Up Paper Animation | storytelling ajaib, pembuka seri | efek "buku terbuka" memikat | butuh pose bertingkat & lipatan; lebih banyak aset per scene | ●●○ | ●●○ | ●●○ |
| 3 | 2.5D Parallax Illustration | hampir semua narasi | kedalaman sinematik dari gambar diam; murah | wajib memisah BG/MG/FG; perlu ruang lebih (overscan) untuk gerak kamera | ●●● | ●●○ | ●●● |
| 4 | Handcrafted Clay Animation | anak, komedi | taktil, lucu, unik | AI clay mudah tidak konsisten (bentuk & warna); gerak asli butuh stop motion | ●●○ | ●○○ | ●○○ |
| 5 | Stop Motion | DIY, kerajinan, komedi | autentik, "dibuat tangan" | idealnya difoto nyata; versi AI → hasil kaku bila hanya pose diam | ●○○ | ●○○ | ●○○ |
| 6 | 3D Stylized Cartoon | anak, edukasi, brand | populer, ekspresif, rapi | AI 3D konsistensi sedang; render 3D asli butuh software 3D | ●●○ | ●●○ | ●●○ |
| 7 | 3D Low Poly | game, teknologi, geografi | bersih, modern, ringan | karakter kurang ekspresif; cocok untuk objek/lingkungan | ●●○ | ●●● | ●●○ |
| 8 | 2D Flat Vector | explainer, bisnis, tips | sangat jelas di layar kecil, cepat, mudah konsisten | bisa terasa generik bila palet & bentuk tidak khas | ●●● | ●●● | ●●● |
| 9 | 2D Cartoon Animation | komedi, anak, sketsa | ekspresi kuat | animasi frame-by-frame butuh tool animasi; renderer hanya pose + gerak | ●●● | ●●○ | ●●○ |
| 10 | Doodle Animation | edukasi santai, catatan visual | personal, ringan | perlu efek "digambar" (tool tambahan) agar terasa hidup | ●●○ | ●●● | ●●○ |
| 11 | Whiteboard Animation | edukasi, proses, tutorial | fokus pada konsep, murah | efek tangan menggambar butuh tool khusus; tanpa itu jadi slide | ●●○ | ●●● | ●○○ |
| 12 | Children's Storybook Illustration | dongeng, parenting, anak | hangat, akrab, mudah disukai keluarga | perlu tekstur & palet konsisten di semua scene | ●●● | ●●○ | ●●● |
| 13 | Watercolor Illustration | puisi, sejarah lembut, emosional | lembut, artistik | tepi transparan cat air menyulitkan cutout karakter | ●●○ | ●○○ | ●●○ |
| 14 | Vintage Storybook | legenda, sejarah, nostalgia | karakter klasik, tekstur kertas tua | warna pudar → kurang kontras di feed; perlu tipografi selaras | ●●● | ●●○ | ●●● |
| 15 | Anime-inspired Illustration | remaja, fantasi, drama | ekspresif, populer | wajah mudah berubah antar-generate; hindari meniru studio/seniman tertentu | ●●○ | ●○○ | ●●○ |
| 16 | Comic Book | aksi, misteri, humor | panel, onomatopoeia, dramatis | teks balon perlu dibuat di editor, bukan di generator | ●●● | ●●○ | ●●○ |
| 17 | Cinematic Photorealistic | dokumenter dramatis, sejarah, sains | imersif, premium | paling sulit konsisten; risiko uncanny & tangan rusak; wajib disclosure AI realistis | ●○○ | ●○○ | ●●○ |
| 18 | Documentary Realism | berita, isu sosial, sejarah | kredibel | gambar AI realistis bisa menyesatkan → pertimbangkan stok/arsip berlisensi; disclosure | ●○○ | ●○○ | ●●○ |
| 19 | Motion Graphics | data, bisnis, tips cepat | dinamis, jelas | animasi kompleks lebih baik di Remotion/After Effects | ●●● | ●●● | ●●○ |
| 20 | Kinetic Typography | kutipan, motivasi, fakta cepat | murah, kuat untuk hook | sangat bergantung timing kata (alignment Stage 12) | ●●● | ●●● | ●●○ |
| 21 | Isometric Illustration | proses, sistem, kota, teknologi | rapi, informatif | perspektif harus konsisten untuk semua aset | ●●● | ●●● | ●●○ |
| 22 | Minimalist Infographic | data, perbandingan, statistik | jelas, profesional | data **wajib** bersumber; jangan visualisasi angka karangan | ●●● | ●●● | ●●○ |
| 23 | Collage Animation | opini, budaya pop, sejarah | unik, eksperimental | hak cipta foto sumber harus aman; komposisi butuh kurasi | ●●● | ●●○ | ●●● |
| 24 | Retro Pixel Art | gaming, nostalgia, humor | ikonik, kontras tinggi | resolusi asli kecil → upscale nearest-neighbour; teks pixel perlu font khusus | ●●● | ●●○ | ●●○ |
| 25 | Mixed Media | eksplorasi, seni, opini | khas, sulit ditiru | aturan campuran harus ditulis jelas di bible agar tidak acak | ●●○ | ●○○ | ●●○ |
| 26 | Custom Art Style | brand/IP pengguna | identitas unik | butuh referensi & bible paling detail; uji 2–3 aset dulu | ? | ? | ? |

## 3. Style anchor prompt (bahasa Inggris)

Style anchor = frasa yang ditempel di **setiap** prompt agar gaya konsisten. Simpan di `asset_manifest.json → style_anchor`. Contoh dasar (sesuaikan palet & detail dari bible):

| Gaya | Anchor awal |
|---|---|
| Paper Cut-Out | layered paper cut-out illustration, visible paper grain, soft drop shadows between layers, clean cut edges, handcrafted diorama feel |
| Pop-Up Paper | pop-up book diorama, folded paper layers standing up from an open book, soft studio light |
| 2.5D Parallax | 2.5D layered illustration with clear depth separation, painterly digital art, soft atmospheric perspective |
| Clay | handcrafted clay figure, plasticine texture with subtle fingerprints, soft studio lighting, miniature set |
| Stop Motion | stop-motion puppet photographed on a miniature set, tactile materials, shallow depth of field |
| 3D Stylized Cartoon | stylized 3D cartoon render, soft global illumination, rounded shapes, appealing proportions |
| 3D Low Poly | low poly 3D render, flat-shaded facets, limited palette, clean studio lighting |
| 2D Flat Vector | flat vector illustration, clean geometric shapes, no gradients, bold limited palette |
| 2D Cartoon | 2D cartoon character art, bold clean outlines, cel shading, expressive poses |
| Doodle | hand-drawn doodle style, marker lines on white paper, playful sketchy linework |
| Whiteboard | black marker line drawing on a clean whiteboard, minimal accent color |
| Children's Storybook | children's picture book illustration, gouache texture, warm soft palette, gentle rounded shapes |
| Watercolor | loose watercolor illustration, soft bleeding edges, paper texture, light washes |
| Vintage Storybook | vintage 1950s storybook illustration, muted lithograph colors, aged paper texture, fine ink lines |
| Anime-inspired | anime-inspired illustration, clean lineart, cel shading, expressive eyes (generic style, no specific studio) |
| Comic Book | comic book art, bold inks, halftone dots, dynamic angles, vivid flat colors |
| Cinematic Photorealistic | cinematic photograph, 35mm lens, natural light, shallow depth of field, film grain |
| Documentary Realism | documentary photo style, natural available light, candid framing, realistic textures |
| Motion Graphics | clean motion graphics frame, flat shapes, bold typography, brand palette |
| Kinetic Typography | bold kinetic typography frame, high-contrast type on solid background |
| Isometric | isometric illustration, 30-degree isometric grid, clean shapes, soft shadows |
| Minimalist Infographic | minimalist infographic, plenty of white space, simple icons, one accent color |
| Collage | mixed paper collage, cut-out photo fragments, torn edges, layered textures |
| Retro Pixel Art | 16-bit pixel art, limited palette, crisp pixels, no anti-aliasing |
| Mixed Media | mixed media illustration combining <medium A> and <medium B>, consistent palette |

Jangan memakai nama seniman/studio hidup atau IP berhak cipta sebagai anchor ("in the style of <studio>"). Deskripsikan ciri visualnya.

## 4. Format opsi untuk pengguna

```
Pilih gaya visual:
A. Paper Cut-Out Art — hangat & khas dongeng; paling natural untuk gerak layer. Konsekuensi: ±16 aset, bayangan antar-lapis harus konsisten.
B. Children's Storybook — akrab untuk keluarga; konsistensi sedang. Konsekuensi: tekstur gouache harus dijaga di semua scene.
C. 2D Flat Vector — paling cepat & jelas di HP; risiko terasa generik.
D. Kombinasi A + 2.5D Parallax ⭐ Rekomendasi — kertas berlapis dengan kedalaman kamera; cocok untuk sungai & lompatan.
Custom — jelaskan atau kirim gambar referensi.
```

## 5. Visual Style Bible

Tulis `05_visual/style_bible.md` dari `templates/visual_style_bible.md`. Wajib berisi:

| Bagian | Isi yang harus spesifik |
|---|---|
| Art style utama | nama + anchor prompt final |
| Character design language | bentuk dasar (bulat/segitiga), tingkat detail, gaya mata |
| Color palette | 5–8 warna HEX + fungsi (latar, karakter, aksen, bahaya) |
| Tekstur | kertas/grain/kuas; intensitas |
| Lighting | arah, suhu warna, waktu hari per setting |
| Shadow | keras/lembut, arah, warna bayangan |
| Outline | ada/tidak, tebal, warna |
| Proporsi karakter | rasio kepala:badan, skala antar-karakter |
| Perspektif | eye-level / sedikit low angle / isometric |
| Komposisi | rule of thirds, ruang kosong untuk teks & UI platform (safe zone) |
| Background treatment | tingkat detail, blur/kedalaman, tanpa karakter |
| Depth & layering | BG / MG / FG / karakter; aturan overscan |
| Camera language | shot dominan, gerak kamera yang diizinkan, intensitas |
| Typography | font judul & teks layar, warna, outline, ukuran minimal |
| Motion language | gerak masuk/keluar, idle, tempo (lihat `11-motion-design.md`) |
| Transition style | 1–2 transisi utama + kapan memakai transisi khusus |
| Global negative prompt | daftar artefak yang dihindari |

## 6. Gambar referensi dari pengguna

- Analisis: palet (ambil HEX dominan), tekstur, outline, proporsi, pencahayaan, komposisi, tingkat detail. Tuliskan sebagai ciri, bukan "salin gambar ini".
- Tanyakan/catat hak penggunaan: milik sendiri, berlisensi, atau hanya inspirasi. Jika karya pihak lain tanpa izin, gunakan hanya sebagai inspirasi umum (bukan input image-to-image) dan hindari meniru karakter/IP spesifik.
- Bila generator mendukung *style reference* / *image prompt*, catat file referensi di bible dan di manifest (`reference_images`).
