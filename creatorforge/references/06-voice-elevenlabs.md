# Stage 6 — ElevenLabs Voice-over Director

Tujuan: menyiapkan tiga output dari naskah yang sudah di-humanize, memvalidasinya untuk model TTS yang dipilih, lalu meminta **persetujuan naskah** sebelum produksi visual.

## 1. Pilih model (cek dulu yang aktual)

ElevenLabs sering merilis model baru. `config/elevenlabs_models.json` berisi daftar terakhir yang dikenal skill ini (dengan status *verified/reported*). Jika API key tersedia, cek model akun: `python3 SKILL_DIR/scripts/cf_elevenlabs.py models` (gratis). Jika ada web search, cek halaman models resmi.

Aturan umum (verifikasi untuk model baru):

| Kebutuhan | Model tipikal | Catatan |
|---|---|---|
| Storytelling ekspresif, emosi, dialog | `eleven_v3` (atau penerusnya, mis. v4 bila tersedia) | mendukung audio tags `[..]`; tidak mendukung SSML `<break>`; batas karakter per request lebih kecil (v3: 5.000) |
| Narasi panjang yang stabil & konsisten | `eleven_multilingual_v2` | **tidak** membaca audio tags sebagai ekspresi; dukung `<break time="0.5s" />` |
| Draf cepat / latensi rendah | `eleven_flash_v2_5`, `eleven_turbo_v2_5` | biaya kredit per karakter lebih rendah; ekspresi terbatas |

## 2. Output A — Clean Script

Narasi final **tanpa** audio tags, siap dibaca manusia. Untuk dialog, label pembicara tetap ada agar pengisi suara manusia tahu siapa bicara.
`python3 SKILL_DIR/scripts/cf_voice.py clean 03_script/script_elevenlabs.txt --out 03_script/script_clean.md`

## 3. Output B — ElevenLabs Ready Script

Narasi lengkap dengan arahan delivery yang sesuai model.

### Audio tags (v3/v4)
Tag adalah instruksi bahasa alami dalam kurung siku, diletakkan **tepat sebelum** frasa yang dipengaruhi. Contoh umum:
- Emosi: `[curious]` `[excited]` `[happy]` `[sad]` `[serious]` `[surprised]` `[mischievously]` `[warm]` `[nervous]` `[sarcastic]`
- Delivery: `[whispers]` `[softly]` `[shouts]` `[slowly]` `[playfully]` `[deadpan]`
- Non-verbal: `[laughs]` `[chuckles]` `[sighs]` `[exhales]` `[gasps]` `[clears throat]`
- Jeda: `[pause]` `[short pause]` `[long pause]`

Prinsip:
- **Jangan** memberi tag di setiap kalimat. Tag hanya di titik perubahan emosi. Narator tunggal: ±≤6 tag per 100 kata. Dialog: umumnya ≤1 tag per giliran bicara.
- Tag harus cocok dengan voice: voice yang tenang tidak akan "berteriak" meyakinkan. Uji 1–2 kali generate.
- Kendalikan delivery juga lewat **tanda baca** (titik = berhenti, koma = jeda pendek, elipsis `...` = jeda ragu/dramatis, tanda tanya = intonasi naik), **line break** antar beat, dan **KAPITAL** untuk penekanan (hemat; akronim mungkin perlu dieja "A-I").
- Tulis angka & simbol seperti diucapkan.

### Model tanpa audio tags (multilingual v2, flash, turbo)
`cf_voice.py convert script_elevenlabs.txt --to eleven_multilingual_v2 --out script_v2.txt` → tag jeda menjadi `<break time="…s" />`, tag lain dihapus; gunakan tanda baca untuk emosi. Batasi jumlah `<break>` (terlalu banyak bisa membuat audio tidak stabil); maksimal ±3 detik per break.

### Dialog multi-karakter
Pisahkan identitas pembicara dari teks yang diucapkan:

```
SPEAKER: KANCIL
[mischievously] Buaya, kamu tahu nggak? Raja hutan sedang membagikan makanan untuk kalian!

SPEAKER: BUAYA
[curious] Serius? Terus, kami harus bagaimana?
```

Label `SPEAKER:` **tidak boleh** ikut dibacakan. Pilihan produksi:
1. **Text to Dialogue API** (model ekspresif): `cf_voice.py dialogue script.txt --voices KANCIL=<id>,BUAYA=<id>,NARATOR=<id> --out 04_audio/dialogue.json` → body request `inputs[{text, voice_id}]`.
2. **Per karakter terpisah**: file per pembicara dibuat otomatis di folder `dialogue/`; generate masing-masing, lalu gabungkan sesuai urutan giliran (`turn_map`).
3. **Manual di aplikasi ElevenLabs** (Studio/Projects) dengan menyalin per giliran.

Validasi sebelum menyerahkan: `cf_voice.py check 03_script/script_elevenlabs.txt --model <model>` (tag vs model, kepadatan tag, label pembicara bocor, batas karakter, angka, kapital). Naskah terlalu panjang untuk satu request → `cf_voice.py chunk --max-chars <90% batas>`; gunakan voice/model/setting yang sama untuk semua chunk.

## 4. Output C — Voice Direction Notes

Tulis `03_script/voice_direction.md` (template `templates/voice_direction.md`):
- Karakter suara & rentang usia (per pembicara), aksen
- Tempo (kata/menit target), energi (1–10), intonasi
- Progresi emosi per beat (tabel beat → emosi → energi)
- Bagian yang **dipercepat**, **diperlambat**, dan yang butuh **penekanan**
- Pengucapan kata/nama sulit (tulis fonetis, mis. "Tragulus = tra-GU-lus")
- Rekomendasi model + voice settings awal (preset di `config/elevenlabs_models.json`: stability, similarity, style, speaker boost; untuk v3: Creative/Natural/Robust)
- Saran pencarian voice di Voice Library (deskripsi, bukan nama voice yang belum diverifikasi)

## 5. Generate audio langsung (opsional, berbayar)

Hanya jika: (a) integrasi tersedia (API key di environment `ELEVENLABS_API_KEY`, atau connector/MCP voice), dan (b) pengguna **menyetujui biaya** setelah melihat estimasi.

```
# 1) dry run: karakter & estimasi kredit (tidak memanggil API)
python3 SKILL_DIR/scripts/cf_elevenlabs.py tts --text-file 03_script/script_elevenlabs.txt --voice-id <ID> --model eleven_v3 --out 04_audio/voiceover.mp3
# 2) setelah pengguna setuju:
python3 SKILL_DIR/scripts/cf_elevenlabs.py tts ... --yes
```
Output: audio + `voiceover.alignment.json` (timestamp per karakter) → langsung dipakai Stage 12. Untuk daftar voice: `cf_elevenlabs.py voices --search "<deskripsi>"`.

Jangan meminta API key ditempel di chat. Jika tidak ada integrasi: serahkan Output B siap salin + Voice Notes, dan minta pengguna mengunggah file audio hasilnya.

## 6. Gate persetujuan naskah

Tampilkan ke pengguna: Clean Script lengkap, estimasi durasi, ringkasan voice direction, dan cuplikan ElevenLabs Ready Script (atau lengkap bila pendek). Tanyakan:
- **A.** Setujui naskah → lanjut ke art direction
- **B.** Revisi (sebutkan bagian/arah: lebih lucu, lebih pendek, ganti hook…)
- **C.** Ganti struktur/gaya narasi

Simpan persetujuan: `cf_project.py approve P script`. Revisi setelah audio dibuat akan memaksa re-generate audio dan re-sync — ingatkan pengguna.
