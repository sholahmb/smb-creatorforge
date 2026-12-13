# Stage 12 — Audio Analysis & Synchronization

**Audio adalah jam utama.** Durasi scene, cut, teks layar, dan subtitle mengikuti voice-over final, bukan estimasi kata/menit.

## 1. Mendapatkan voice-over

Urutan pilihan:
1. Pengguna mengunggah file final (MP3/WAV/M4A) → simpan `04_audio/voiceover.<ext>`.
2. TTS via `cf_elevenlabs.py tts|dialogue` **setelah persetujuan biaya** → menghasilkan audio + `*.alignment.json` (timestamp per karakter).
3. Connector/MCP voice lain yang tersedia (dengan persetujuan biaya).

Tanpa audio final, render hanya boleh sebagai **animatic** berbasis estimasi dan diberi label demikian.

## 2. Analisis

```
cf_audio.py analyze 04_audio/voiceover.mp3 --out 04_audio/audio_analysis.json
```
Hasil: durasi, sample rate, loudness terintegrasi (LUFS), true peak, LRA, silence awal/akhir, peta jeda, segmen bicara, rekomendasi. Tindak lanjut:
- Silence awal >0,4 s atau akhir >0,8 s → `cf_audio.py normalize in --out out --trim`.
- Loudness jauh dari target (−14 LUFS untuk platform sosial) → `normalize` (two-pass loudnorm, TP −1,5 dBTP). Render akhir juga menormalkan mix.
- Durasi vs target: lebih panjang >10% → diskusikan memotong naskah atau menaikkan tempo voice (lebih baik regenerate daripada mempercepat audio >1,1×).

Musik: `cf_audio.py analyze 04_audio/music/track.mp3 --beats` → estimasi BPM & beat (verifikasi dengan telinga).

## 3. Word timing (paling akurat → fallback)

| Sumber | Cara | Biaya |
|---|---|---|
| ElevenLabs TTS *with-timestamps* | otomatis dari `cf_elevenlabs.py tts/dialogue` | termasuk TTS |
| ElevenLabs Forced Alignment | `cf_elevenlabs.py align --audio vo.mp3 --text script_clean.txt --out vo.alignment.json` | berbayar → **minta izin** |
| Whisper / faster-whisper lokal | bila terpasang: `whisper vo.mp3 --word_timestamps True --output_format json` | gratis, CPU/GPU lokal |
| Jeda (silencedetect) | `audio_analysis.json` | gratis; akurasi tingkat kalimat |
| Skala proporsional | `--duration` | gratis; paling kasar |

Normalisasi ke satu format:
```
cf_sync.py words <alignment-or-transcript.json> --out 04_audio/words.json
```
Audio tags (`[laughs]` dll.) dan label `SPEAKER:` diabaikan otomatis.

## 4. Retime storyboard

```
cf_sync.py retime 07_storyboard/storyboard.json --words 04_audio/words.json --audio 04_audio/voiceover.mp3
#   atau fallback:
cf_sync.py retime 07_storyboard/storyboard.json --analysis 04_audio/audio_analysis.json
```
- Kata-kata narasi tiap scene dicocokkan ke words.json (toleran terhadap perbedaan ejaan kecil, angka, tanda baca).
- Batas scene = awal kata pertama scene − 0,12 s (cut sedikit sebelum suara), tanpa celah.
- Scene terakhir berakhir di akhir audio + `tail_s`.
- `timing_source` diperbarui; salinan `.bak` disimpan.
- Peringatan muncul bila kecocokan rendah (naskah berubah setelah audio dibuat?) → perbarui narasi storyboard sesuai audio, lalu ulangi.

## 5. Musik & SFX

- `audio.music {file, gain_db (≈ −18 s/d −22), duck: true}` → renderer melakukan ducking sidechain di bawah voice-over.
- Musik: pilih yang berlisensi jelas (library bebas royalti, musik milik pengguna, atau generator musik dengan lisensi komersial). Catat sumber & lisensi di `11_publishing/credits.md`.
- `sfx[] {file, at, gain_db}`: `at` relatif ke awal scene; tempatkan di frame aksi (lompatan, percikan), bukan di tengah kata penting. Gunakan secukupnya.
- Cut di beat musik bila memungkinkan; transisi besar di downbeat.

## 6. Validasi sinkronisasi

- `cf_validate.py --project P` mengecek kontinuitas scene dan selisih durasi VO vs storyboard (toleransi `audio.sync_tolerance_s`).
- `cf_subtitles.py check` mengecek kecepatan baca dan overlap.
- Setelah render: tonton/periksa stills di titik cut; dengarkan apakah SFX & cut tepat.
