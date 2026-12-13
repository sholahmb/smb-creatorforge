# Stage 9 — Visual Asset & Image Prompt Generation

Tujuan: daftar aset lengkap yang dibutuhkan naskah, masing-masing dengan prompt mandiri dan spesifikasi teknis, siap di-generate atau diunggah.

## Daftar isi
1. Membedah naskah menjadi aset
2. Kategori A–M & penamaan
3. Field wajib per aset
4. Menulis prompt yang mandiri
5. Layer & parallax
6. Generate vs. paket prompt
7. Menerima file dari pengguna
8. Contoh: Kancil & Buaya

## 1. Membedah naskah

Jangan "satu gambar per paragraf". Untuk setiap beat/scene tanyakan:
- **Di mana?** → background (dan sudut pandang berbeda = background berbeda: tepi sungai, sungai dari atas, sungai dari samping).
- **Siapa & sedang apa/merasa apa?** → ekspresi/pose karakter.
- **Apa yang bisa bergerak terpisah?** → foreground (dedaunan), midground (gelombang, batu), props.
- **Apa yang menjelaskan informasi?** → diagram/infografik (data wajib bersumber).
- **Apa yang memberi energi?** → VFX (percikan, debu, garis gerak, simbol reaksi "!" "?"), atmosfer (kabut, partikel, sinar).
- **Teks apa yang harus terbaca?** → text overlay (lebih baik dibuat renderer/editor, bukan generator gambar).

Lalu gabungkan duplikat: satu aset dipakai lintas scene bila memungkinkan.

## 2. Kategori & prefix

| Kat. | Kategori | Prefix ID | Folder `06_assets/` | Transparan |
|---|---|---|---|---|
| A | Character | `CHAR_` | characters | ya |
| B | Expression | `CHAR_`/`EXP_` | characters | ya |
| C | Pose | `CHAR_`/`POSE_` | characters | ya |
| D | Background | `BG_` | backgrounds | tidak |
| E | Foreground | `FG_` | foreground | ya |
| F | Midground | `MG_` | midground | ya |
| G | Props | `PROP_` | props | ya |
| H | Educational diagram | `DIAG_` | diagrams | sesuai kebutuhan |
| I | Visual effects | `FX_` | fx | ya |
| J | Atmosphere | `ATM_` | fx | ya |
| K | Text overlay | `TXT_` | overlays | ya |
| L | Thumbnail | `THUMB_` | thumbnail | tidak |
| M | Branding | `BRAND_` | branding | ya |
| – | Reference sheet | `REF_` | characters/reference | tidak |

Regex ID: `^(CHAR|EXP|POSE|BG|FG|MG|PROP|DIAG|FX|ATM|TXT|THUMB|BRAND|REF)_[A-Z0-9]+(_[A-Z0-9]+)*$`. File = `<ASSET_ID>.png`.

## 3. Field per aset (`asset_manifest.json`)

| Field | Keterangan |
|---|---|
| `asset_id`, `file` | unik; file mengikuti ID |
| `category` | lihat tabel |
| `description` | bahasa pengguna, singkat |
| `story_function` | mengapa aset ini perlu ada |
| `scenes` | diisi otomatis oleh `cf_assets.py sync` dari storyboard |
| `character_ref` | ID karakter (wajib untuk kategori karakter) |
| `prompt` | bagian spesifik aset (pose, ekspresi, objek, setting) dalam bahasa Inggris |
| `negative_prompt` | tambahan khusus aset (yang global ada di `global_negative`) |
| `art_style` | default dari style bible; isi bila berbeda |
| `camera_angle`, `composition`, `lighting` | mis. "eye-level side view", "subject centered with headroom", "soft morning light from upper left" |
| `background_requirements` | untuk BG: "empty, no characters, space in lower third for characters" |
| `aspect_ratio`, `resolution` | BG = rasio video (overscan bila ada gerak kamera besar); karakter ±900×1200+ |
| `transparent` | true untuk layer |
| `motion` | "slides in from right, idle bob", "drifts left slowly" |
| `status` | planned → prompted → generated/uploaded → approved (atau placeholder/rejected) |
| `source`, `seed`, `notes` | asal file (generator/model/pengguna), seed bila ada |

Validasi kapan saja: `cf_assets.py check 05_visual/asset_manifest.json --root P`.

## 4. Prompt yang mandiri

Setiap prompt akhir = **subjek + aksi/ekspresi** + **identitas karakter (master prompt)** + **style anchor** + **kamera/komposisi/cahaya** + **syarat latar/transparansi** + (negative prompt). `cf_assets.py prompts --generator <midjourney|sdxl|flux|dalle|ideogram|generic>` merangkai semuanya dan menambahkan sintaks generator (mis. `--ar 9:16 --no ...` untuk Midjourney; "Avoid: ..." untuk generator tanpa negative prompt).

Aturan:
- Bahasa Inggris (kecuali generator lebih baik dengan bahasa lain).
- Konkret: "leaping mid-air from one crocodile's back to the next, legs tucked, ears back" > "jumping".
- Satu subjek utama per aset layer. Jangan meminta teks di dalam gambar (generator sering salah eja) — teks ditambahkan di renderer.
- Untuk transparan: "isolated subject, full body inside frame, nothing cropped, transparent background (or flat solid #00FF00 if unsupported), no ground shadow". Margin cukup di sekeliling subjek.
- Background: "no characters, empty scene", ruang kosong di area tempat karakter akan diletakkan, horizon/perspektif konsisten antar-background yang bersambung.
- Hindari nama seniman hidup, merek, karakter berhak cipta.

## 5. Layer & parallax

- Pisahkan BG (jauh, bergerak paling lambat) → MG (sedang) → karakter → FG (dekat, bergerak paling cepat, sering blur/gelap). Ini yang membuat gerak 2.5D terasa hidup.
- Jangan menggabungkan karakter + latar dalam satu gambar bila pemisahan memungkinkan.
- Background perlu **overscan** untuk gerak kamera: renderer melakukan supersample 2× dan zoom; untuk pan besar buat background lebih lebar (mis. 1.3× lebar frame) dan catat di `notes`.
- Foreground: elemen di tepi frame (daun di kiri/kanan/bawah), tengah kosong agar tidak menutupi aksi.

## 6. Generate vs. paket prompt

Tunjukkan daftar aset (tabel ID, kategori, scene, deskripsi) → minta persetujuan rencana visual (gate `visual_plan`). Lalu tawarkan jalur pembuatan gambar sesuai yang tersedia:

```
Bagaimana gambar akan dibuat?
A. Otomatis via OpenAI API — perlu OPENAI_API_KEY (tagihan API terpisah dari langganan ChatGPT); estimasi biaya ditampilkan dulu.
B. Manual di ChatGPT — saya siapkan prompt siap tempel + panduan; Anda unggah hasilnya.
C. Generator lain (Midjourney, Flux, SDXL, Ideogram, …) — prompt dalam format generator itu.
D. Tool/connector gambar yang terhubung di sesi ini (bila terdeteksi).
⭐ Rekomendasi: <A bila key tersedia, B bila pengguna punya ChatGPT, D bila ada tool> — alasan singkat.
```
Simpan pilihan: `cf_project.py set P decisions.image_generator='"openai_api|chatgpt_manual|midjourney|…"'`.

### 6a. Otomatis — OpenAI Images API (`cf_openai_images.py`)
1. Cek model akun (gratis): `cf_openai_images.py models`. Nama model, ukuran, dan harga berubah — `config/image_generators.json` hanya titik awal (lihat `status`).
2. **Reference sheet dulu**: `cf_openai_images.py generate 05_visual/asset_manifest.json --root P --category reference_sheet` → tampilkan *dry run* (jumlah gambar, ukuran, kualitas, estimasi USD) → setelah pengguna setuju ulangi dengan `--yes`.
3. Tunjukkan sheet ke pengguna. Setelah disetujui: `cf_assets.py set-status 05_visual/asset_manifest.json REF_<CHAR>_001_SHEET approved`. Script **menolak** membuat aset karakter dari sheet yang belum disetujui atau belum ada (kecuali `--allow-unapproved-ref` / `--no-reference` atas permintaan pengguna).
4. Sisa aset: `generate … --root P` (dry run) → persetujuan biaya → `--yes`. Aset karakter otomatis dibuat **dari** reference sheet (endpoint edits dengan gambar referensi) untuk menjaga identitas.
5. Aset transparan: `background=transparent` bila model mendukung; bila tidak/ditolak, script meminta latar hijau #00FF00 dan menghapusnya otomatis (`--green-screen` untuk memaksa jalur ini).
6. Hasil berstatus `generated` (bukan `approved`). Jalankan `cf_assets.py check`, tunjukkan gambar ke pengguna, tolak/ulang yang menyimpang (`--assets ID --force`), lalu `set-status … approved`.
7. Opsi biaya: `--quality low` untuk draf/animatic, `medium` default, `high` untuk aset hero/thumbnail. `--max-images` membatasi jumlah per run (default 20).

### 6b. Manual — ChatGPT (`--generator chatgpt`)
`cf_assets.py prompts 05_visual/asset_manifest.json --generator chatgpt --outdir 05_visual/prompts` menghasilkan:
- `prompts_chatgpt.md` — panduan langkah demi langkah + satu prompt per aset dalam bahasa alami, berisi rasio yang dipilih di ChatGPT (portrait/landscape/square), file reference sheet yang harus dilampirkan, instruksi latar transparan dengan cadangan hijau polos (dan larangan pola kotak-kotak palsu), larangan teks, dan "Avoid: …".
- `chatgpt_session_starter.txt` — pesan pertama untuk percakapan ChatGPT proyek ini (gaya tetap, satu gambar per pesan, aturan referensi & latar).

Pandu pengguna: satu percakapan per proyek → reference sheet dulu dan setujui → lampirkan sheet untuk setiap aset karakter → unduh PNG → unggah ke Claude dengan menyebut Asset ID → `cf_assets.py link` (+ `cutout` bila latar hijau/putih polos). Untuk perbaikan kecil, minta ChatGPT *mengedit* gambar yang sudah benar.

### 6c. Generator lain / tanpa generator
- Tool/connector gambar di sesi (bila benar-benar terdeteksi dan biaya disetujui): reference sheet dulu → setujui → sisanya dengan referensi; simpan dengan `cf_assets.py link ... --status generated --source "<tool/model>"`.
- Generator lain: `cf_assets.py prompts --generator <midjourney|flux|sdxl|dalle|ideogram|generic> --outdir 05_visual/prompts` (MD/CSV/JSON).
- Katakan dengan jelas bila **yang dibuat baru prompt, bukan gambar**.

Sambil menunggu gambar final, buat placeholder (`cf_assets.py placeholders`) dan render animatic untuk cek timing.

## 7. Menerima file dari pengguna

- `cf_assets.py link <manifest> <ASSET_ID> <file> --root P --status uploaded` (menyalin & menamai ulang otomatis).
- Latar polos/green screen → `cf_assets.py cutout raw.png --out 06_assets/characters/<ID>.png [--trim 24]`. Hasil tetap diperiksa visual; untuk bulu/rambut halus sarankan tool remove-background khusus.
- `cf_assets.py check` → perbaiki: transparansi, subjek terpotong, resolusi rendah, nama file ≠ ID.
- Tinjau konsistensi (lihat `08-character-consistency.md` §6) sebelum `status: approved`.

## 8. Contoh: Kancil & Buaya (diturunkan dari naskah, bukan daftar wajib)

| ID | Kategori | Fungsi |
|---|---|---|
| CHAR_KANCIL_001_NEUTRAL | character | perkenalan |
| CHAR_KANCIL_002_THINKING | expression | menyusun rencana |
| CHAR_KANCIL_003_MISCHIEVOUS | expression | menipu buaya |
| CHAR_KANCIL_004_JUMPING | pose | melompati punggung buaya |
| CHAR_KANCIL_005_LAUGHING | expression | payoff |
| CHAR_BUAYA_001_CURIOUS | character | muncul dari sungai |
| CHAR_BUAYA_002_ROW | pose | buaya berbaris |
| CHAR_BUAYA_003_ANGRY | expression | sadar ditipu |
| BG_RIVERBANK_001 | background | tepi sungai |
| BG_RIVER_TOP_001 | background | sungai dari atas (adegan berbaris) |
| MG_RIVER_WAVES_001 | midground | gelombang bergerak |
| FG_LEAVES_001 | foreground | dedaunan tepi frame |
| PROP_CUCUMBER_001 | prop | tujuan kancil |
| FX_SPLASH_001 | vfx | percikan saat buaya muncul |
| FX_DUST_001 | vfx | debu saat berlari |
| REF_KANCIL_001_SHEET / REF_BUAYA_001_SHEET | reference_sheet | jangkar identitas |

Versi 60 detik yang lebih ramping (16 aset — hanya yang benar-benar dipakai storyboard) ada di `examples/kancil-buaya/05_visual/asset_manifest.json`: lebih sedikit aset berarti lebih sedikit biaya dan risiko inkonsistensi.
