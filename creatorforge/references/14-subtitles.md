# Stage 14 — Subtitle & Caption Generator

Sebagian besar penonton short-form menonton tanpa suara di awal. Subtitle harus akurat, mudah dibaca sekilas, dan tidak menutupi visual penting.

## 1. Sumber timing

1. `04_audio/words.json` dari `cf_sync.py words` (akurat, per kata) — **utamakan ini**.
2. `storyboard.json` (perkiraan: kata disebar sesuai panjang di dalam scene) — hanya bila belum ada word timing; beri label "perkiraan".

Teks subtitle = narasi **bersih**: tanpa audio tag `[...]`, tanpa label `SPEAKER:`, tanpa `<break>`. Ejaan mengikuti Clean Script (bukan ejaan fonetis untuk TTS — mis. naskah TTS "A-I" → subtitle "AI").

## 2. Preset

| Preset | Kata/cue | Baris | Kar/baris | Untuk |
|---|---|---|---|---|
| `social` | 2–5 | ≤2 | ≤22 | Shorts/TikTok/Reels (default 9:16) |
| `karaoke` | 1–3 | 1 | ≤18 | gaya "kata pop" energik, kinetic |
| `standard` | ≤14 | ≤2 | ≤42 | YouTube long-form, edukasi, aksesibilitas |

Aturan pemenggalan: putus di tanda baca dan jeda (>0,45 s), jangan memisahkan kata yang satu frasa (angka + satuan, nama orang), maks ±17–20 karakter/detik, durasi cue 0,5–3 s (social).

## 3. Perintah

```
cf_subtitles.py --words 04_audio/words.json --preset social --outdir 09_subtitles --ass --highlight --width 1080 --height 1920
cf_subtitles.py check 09_subtitles/captions.srt --preset social
```
Output: `captions.srt` (upload ke platform), `captions.vtt` (web), `captions.ass` (burn-in bergaya; `--highlight` mewarnai kata aktif).

Burn-in: `cf_render.py render P --subtitles 09_subtitles/captions.ass`.

## 4. Gaya

- Font tebal sans-serif yang mendukung karakter bahasa pengguna; outline hitam 4–6 px atau box semi-transparan; putih + 1 warna highlight dari palet style bible.
- Posisi 9:16: di atas zona UI bawah (margin bawah ±24% tinggi), tidak di area kanan yang tertutup ikon. Jangan bertabrakan dengan `on_screen_text` — bila scene punya teks layar di area yang sama, pindahkan teks layar ke `upper`.
- Konsisten di seluruh video; jangan ganti gaya per scene.

## 5. Burn-in atau file terpisah?

| Pilihan | Kelebihan | Kekurangan |
|---|---|---|
| Burn-in (ASS) | gaya penuh, tampil di semua tempat | tidak bisa dimatikan; dobel bila platform juga auto-caption |
| File SRT/VTT | aksesibel, bisa diterjemahkan, terbaca mesin | gaya ditentukan platform |
| Keduanya | burn-in untuk short-form + SRT untuk YouTube | perlu dua render bila ingin versi bersih |

Rekomendasi default: short-form → burn-in; YouTube long-form → unggah SRT (dan opsional versi burn-in).

## 6. QA subtitle

`cf_subtitles.py check`: cue terlalu cepat dibaca, terlalu panjang, overlap, durasi terlalu pendek. Lalu cek manual di stills/video: ejaan nama, angka, istilah; tidak ada tag yang lolos; sinkron dengan suara (±0,15 s).
