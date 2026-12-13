# Stage 11 — Motion Design Director

Gerak harus **melayani cerita**: mengarahkan mata, menegaskan emosi, dan menjaga ritme. Gerak tanpa alasan = noise.

## 1. Bahasa gerak (tulis di Visual Style Bible)

| Aspek | Keputusan | Contoh (dongeng paper cut-out) |
|---|---|---|
| Tempo dasar | lambat / sedang / cepat | sedang, memantul |
| Kamera | gerak yang diizinkan + intensitas maks | push_in/ken_burns ≤0.12; pan untuk perjalanan |
| Karakter masuk/keluar | gaya | slide dari sisi arah perjalanan, pop untuk kejutan |
| Idle | tipe | bob ringan; talk saat berbicara |
| Lingkungan | gerak sekunder | daun drift, gelombang MG |
| Transisi | 1–2 utama | fade 0.3 s; wipe searah gerak untuk perpindahan tempat |
| Aksen | kapan gerak "keras" | shake hanya di momen benturan/marah |

## 2. Preset renderer (`cf_render.py`)

**Kamera background** (`scene.camera.move`, `intensity` 0.03–0.25, `focus {x,y}`):

| Move | Efek | Pakai untuk |
|---|---|---|
| `static` | diam | dialog tenang, teks penting |
| `push_in` | mendekat | ketegangan naik, fokus ke detail, reveal |
| `pull_out` | menjauh | reveal skala/konteks, penutup |
| `pan_left` / `pan_right` | geser horizontal | perjalanan, mengikuti arah gerak karakter |
| `tilt_up` / `tilt_down` | geser vertikal | dari langit ke tanah, memperkenalkan tinggi/kedalaman |
| `ken_burns` / `ken_burns_reverse` | zoom + geser halus | default "hidup tapi tenang" |
| `drift` | geser sangat pelan | atmosfer, jeda |

Easing kamera memakai smoothstep (tidak linear kaku).

**Layer** (`enter`/`exit`: `slide_left|slide_right|slide_up|slide_down|fade|pop|none`, `duration`, `delay`):
- `slide_*` = **arah gerak**. `enter: slide_right` = masuk dari tepi kiri sambil bergerak ke kanan; `exit: slide_right` = keluar lewat tepi kanan; `slide_up` = naik dari bawah / keluar lewat atas; `slide_down` = turun dari atas / keluar lewat bawah. Karakter yang berjalan ke kanan memakai `slide_right` untuk masuk dan keluar. Durasi 0.35–0.6 s, ease-out.
- `pop` → muncul dengan sedikit naik; untuk kejutan, props, teks.
- `fade` → lembut; untuk ekspresi yang berganti di posisi sama (swap pose).
- `idle`: `bob` (napas/mantul), `talk` (mantul cepat kecil saat bicara), `sway` (goyang kiri-kanan), `hover` (melayang), `shake` (gemetar/marah/benturan); `{"type":"bob","amplitude":1.5}` untuk memperbesar.
- `drift {dx, dy}`: pergeseran linear sepanjang scene (pecahan kanvas). Parallax: BG digerakkan kamera; MG `dx` kecil (0.01–0.02); FG `dx` lebih besar (0.03–0.05) **berlawanan** atau searah pan untuk kedalaman.

Periksa posisi akhir di `cf_render.py stills` bila ragu.

**Transisi** (`transition_in.type`): cut, fade, fadeblack, fadewhite, dissolve, wipeleft/right/up/down, slideleft/right/up/down, circleopen/close, radial, smoothleft/right, zoomin, pixelize, hblur (FFmpeg xfade). Durasi 0.2–0.5 s; `cut` untuk energi/komedi.

## 3. Prinsip

1. **Motivasi**: setiap gerak punya alasan (arah perjalanan, emosi, penekanan).
2. **Satu fokus**: jangan menggerakkan kamera keras sekaligus karakter masuk sekaligus teks pop. Bertahap: kamera halus + 1 aksi utama.
3. **Kontinuitas arah**: karakter yang berlari ke kanan tetap ke kanan antar-scene; kamera pan searah.
4. **Swap pose = cerita**: ganti aset ekspresi di momen emosi berubah (bisa dua layer di scene sama dengan `start/end` berbeda dan `fade`).
5. **Ritme**: cut/transisi di batas kalimat atau di beat musik (`cf_audio.py analyze music --beats`), bukan di tengah kata.
6. **Hook**: frame pertama sudah bergerak (push_in/pop), tanpa fade-in dari hitam panjang.
7. **Aksesibilitas**: hindari kedip cepat/strobo; shake singkat dan ringan.

## 4. Di luar kemampuan renderer

Animasi rig (kaki berjalan, mulut lip-sync, bone), partikel kompleks, 3D kamera nyata, morphing → arahkan ke Remotion (bila tersedia), After Effects/Rive/Spine, CapCut keyframe, atau video generation (image-to-video) dengan persetujuan biaya. Tulis arahan gerak di storyboard `notes` agar editor/animator bisa mengeksekusi. Lihat `13-video-production.md` §4.
