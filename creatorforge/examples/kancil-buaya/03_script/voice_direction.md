# Voice Direction Notes — Kancil dan Buaya

## Ringkasan
| Item | Arahan |
|---|---|
| Model | `eleven_v3` (audio tags, dialog multi-speaker). Alternatif stabil: `eleven_multilingual_v2` via `cf_voice.py convert` |
| Bahasa / aksen | Indonesia sehari-hari, netral, ramah anak |
| Tempo target | ±150 kata/menit (humoris), jeda jelas di hitungan "satu… lima" |
| Energi (1–10) | 6 (narator) · 7 (Kancil) · 5 (Buaya) |
| Voice settings awal | v3: *Natural*; naikkan ke *Creative* bila emosi kurang hidup |

## Pembicara
| Speaker | Karakter suara | Usia | Warna | Cara bicara | Cari di Voice Library |
|---|---|---|---|---|---|
| NARATOR | pendongeng hangat | 30–40 | hangat, sedikit serak | tersenyum, jelas | "warm Indonesian storyteller, friendly, mid-30s" |
| KANCIL | cerdik, jahil | remaja/young adult | ringan, cerah | cepat, nada naik-turun | "playful young Indonesian voice, bright" |
| BUAYA | besar, lugu | dewasa | berat, bulat | lambat, sedikit bingung | "deep slow friendly male voice, comedic" |

## Progresi emosi
| Scene | Emosi | Energi | Catatan |
|---|---|---|---|
| S01–S02 | penasaran → masalah | 5 | jeda kecil sebelum "penuh buaya lapar" |
| S03–S05 | jahil, meyakinkan | 7 | Kancil sedikit "menjual"; Buaya polos |
| S06–S07 | ritmis, seru | 8 | hitungan dibaca berirama, tiap angka satu ketukan |
| S08 | lega | 5 | "Hup!" pendek |
| S09–S10 | kaget → tawa | 7 | tawa Kancil ringan, tidak mengejek berlebihan |
| S11 | hangat, reflektif | 4 | perlambat "Mereka kalah… karena nggak pernah bertanya." |

## Kecepatan & penekanan
- **Dipercepat:** S05 "Gampang. Berbaris yang rapi…"
- **Diperlambat:** S11 kalimat terakhir.
- **Penekanan:** "penuh buaya lapar", "nggak pernah bertanya".
- **Jeda dramatis:** sebelum "penuh buaya lapar" dan sebelum "karena nggak pernah bertanya".

## Pengucapan
| Kata | Di naskah TTS | Cara ucap |
|---|---|---|
| nggak | nggak | ng-gak (informal, bukan "tidak") |
| Hup | Hup! | pendek, napas keluar |

## Produksi
- Text to Dialogue: `cf_voice.py dialogue 03_script/script_elevenlabs.txt --voices NARATOR=<id>,KANCIL=<id>,BUAYA=<id> --out 04_audio/dialogue.json`
- Generate hanya setelah pengguna menyetujui estimasi kredit (`cf_elevenlabs.py dialogue … --yes`).
