# Stage 8 — Character Consistency Engine

Tujuan: karakter yang sama terlihat sama di semua scene, pose, dan ekspresi — dengan generator apa pun.

## 1. Character Bible (per karakter)

Tulis `05_visual/character_bible.md` (template `templates/character_bible.md`). Setiap field harus **spesifik dan dapat digambar**, bukan kata sifat kabur ("lucu", "keren").

| Field | Contoh (Kancil) |
|---|---|
| Character ID | `KANCIL` (huruf besar, tanpa spasi; dipakai di semua asset ID) |
| Nama | Kancil |
| Spesies/tipe | kancil Jawa (mouse-deer) |
| Peran | protagonis cerdik yang menipu buaya |
| Kepribadian | percaya diri, jahil, cepat berpikir; tidak jahat |
| Bentuk tubuh | ramping, kaki panjang tipis, badan kompak |
| Proporsi | kepala ±1/3 tinggi badan; kaki ±1/2 tinggi total |
| Bentuk wajah | moncong runcing pendek, pipi bulat |
| Mata | besar, almond, gelap, highlight putih |
| Rambut/bulu | bulu kayu manis, perut & leher krem |
| Warna utama | #B5651D, #F4EDE1, #3B2A1A |
| Pakaian | tidak ada |
| Aksesori | tidak ada (konsisten: jangan tiba-tiba memakai syal) |
| Ciri khas | alis kertas cokelat tua yang ekspresif; tanpa tanduk |
| Skala relatif | tinggi kancil ≈ 0,35 × panjang tubuh buaya |
| Siluet | segitiga ramping, telinga runcing kecil |
| Ekspresi khas | senyum miring satu sisi |

Gunakan bahasa pengguna untuk penjelasan, bahasa Inggris untuk prompt.

## 2. Master character prompt

Satu paragraf bahasa Inggris (±40–80 kata) yang memuat **semua ciri identitas yang terlihat**: spesies, bentuk, proporsi, warna (sebut warna + HEX bila generator memahaminya), ciri khas, hal yang **tidak** dimiliki ("no antlers"). Tanpa pose/ekspresi/latar — itu ditambahkan per aset.

Simpan di `asset_manifest.json → characters[].master_prompt`. `cf_assets.py prompts` otomatis menggabungkan: prompt aset + master prompt + style anchor + kamera/komposisi/lighting + syarat transparansi, sehingga setiap prompt **berdiri sendiri**.

## 3. Reference sheet (bila dibutuhkan)

Buat bila karakter muncul di ≥3 scene atau ≥3 pose. Isi: front, side, back, three-quarter, full body, expression sheet, pose sheet, skala relatif antar-karakter. Asset ID: `REF_<CHAR>_001_SHEET`.

Urutan kerja:
1. Generate reference sheet → tunjukkan ke pengguna → **setujui dulu** (gate `visual_plan`).
2. Pakai sheet yang disetujui sebagai referensi untuk semua aset karakter berikutnya.

## 4. Daftar ekspresi & pose = kebutuhan naskah

Telusuri storyboard/naskah beat per beat: apa yang dilakukan dan dirasakan karakter di setiap scene? Hanya buat ekspresi/pose yang **dipakai**. Satu aset bisa dipakai di beberapa scene (catat di `scenes`). Jangan menambah pose "untuk jaga-jaga".

Daftar umum (pilih seperlunya): neutral, happy, laughing, sad, angry, surprised, scared, confused, thinking, suspicious, mischievous, talking, walking, running, jumping, sitting, hiding, pointing, looking back, interacting with objects.

Penamaan: `CHAR_<CHAR>_<NNN>_<VARIAN>` — mis. `CHAR_KANCIL_001_NEUTRAL`, `CHAR_KANCIL_002_RUNNING`, `CHAR_BUAYA_002_ANGRY`. File: `<ASSET_ID>.png` di `06_assets/characters/`. Nomor urut unik per karakter.

## 5. Teknik konsistensi (urut dari paling efektif)

1. **Reference image / character reference / image-to-image** dari sheet yang disetujui (mis. fitur *character reference*, *image prompt*, *IP-Adapter*, *edit image* — tergantung generator yang benar-benar tersedia; cek dulu).
2. **Prompt identik**: master prompt + style anchor yang sama persis, hanya bagian pose/ekspresi yang berubah.
3. **Palet terkunci**: sebut HEX/warna nama yang sama.
4. **Generate dalam satu sesi/batch** dengan setting sama; untuk ekspresi, minta *expression sheet* dalam satu gambar lalu potong.
5. **Seed** hanya pelengkap: seed yang sama + prompt berbeda tidak menjamin identitas sama. Jangan mengandalkan seed saja.
6. **Edit, jangan generate ulang**: untuk perbedaan kecil (mulut terbuka/tertutup), pakai inpainting/edit pada gambar yang sudah benar.
7. **Model terlatih (LoRA/custom model)** untuk seri panjang — hanya bila pengguna punya akses dan mau.

## 6. QA konsistensi (sebelum storyboard final)

Letakkan semua aset karakter berdampingan (contact sheet). Periksa: warna bulu/kulit, bentuk mata, jumlah jari/kaki, aksesori, proporsi, skala antar-karakter, arah cahaya, tebal outline, tekstur. Tolak (`status: rejected`) aset yang menyimpang dan generate ulang dengan referensi. Pastikan karakter **tidak terpotong** (kaki, ekor, telinga) dan berlatar transparan — `cf_assets.py check` memberi peringatan *touches edge* & *needs transparent background*; latar polos/green screen bisa dihapus dengan `cf_assets.py cutout`.
