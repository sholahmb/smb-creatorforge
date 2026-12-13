# Storyboard — kancil-buaya

Format 9:16 1080x1920 @ 30fps | timing: **estimate** | audio: 04_audio/voiceover.wav 60.0s

Musik: Gamelan-inspired playful pluck + light percussion, 100-110 BPM. Calm intro (S01-S02), bouncy groove during the trick (S03-S07), short stop before the landing (S08), warm resolve on the moral (S11).

## S01 · 0:00.0–0:05.7 (5.7s)
> Kancil itu kecil. Tapi coba lihat sungainya... penuh buaya lapar.

- **Tujuan:** Hook: kontras makhluk kecil vs bahaya besar dalam 3 detik pertama  
- **Setting:** Tepi sungai tropis, pagi berkabut  
- **Background:** BG_RIVERBANK_001  
- **Karakter (aset):** CHAR_KANCIL_001_NEUTRAL in:slide_right idle:bob  
- **Ekspresi/aksi:** KANCIL: neutral/berdiri di tepi sungai  
- **Props/foreground/FX:** FG_LEAVES_001  
- **Kamera:** wide · push_in (0.12)  
- **Gerak karakter:** Kancil masuk dari kiri lalu diam bernapas · **Gerak lingkungan:** Daun foreground bergeser pelan (parallax)  
- **Transisi masuk:** cut · **Teks layar:** Sungai penuh buaya  
- **SFX:** whoosh masuk@0.1s · **Musik:** intro tenang  
- **Catatan:** Hook harus terbaca tanpa suara: teks muncul saat kata 'buaya'.

## S02 · 0:05.7–0:13.0 (7.3s)
> Di seberang, pohon timun lagi berbuah ranum. Kancil lapar banget. Masalahnya, nggak ada jembatan.

- **Tujuan:** Tujuan & hambatan  
- **Setting:** Tepi seberang dengan pohon timun  
- **Background:** BG_FAR_BANK_001  
- **Karakter (aset):** -  
- **Ekspresi/aksi:** -  
- **Props/foreground/FX:** PROP_TIMUN_001 in:pop idle:sway  
- **Kamera:** wide · pan_right (0.1)  
- **Gerak karakter:** - · **Gerak lingkungan:** Pohon timun bergoyang pelan  
- **Transisi masuk:** slideleft · **Teks layar:** -  
- **SFX:** - · **Musik:** intro tenang  

## S03 · 0:13.0–0:19.3 (6.3s)
> Buaya! Kamu tahu nggak? Raja hutan lagi bagi-bagi daging buat kalian semua!

- **Tujuan:** Tipu daya dimulai  
- **Setting:** Tepi sungai  
- **Background:** BG_RIVERBANK_001  
- **Karakter (aset):** CHAR_KANCIL_003_MISCHIEVOUS in:fade idle:talk  
- **Ekspresi/aksi:** KANCIL: mischievous/berbicara ke arah sungai  
- **Props/foreground/FX:** FG_LEAVES_001  
- **Kamera:** medium · push_in (0.08)  
- **Gerak karakter:** Mantul kecil saat bicara · **Gerak lingkungan:** Daun bergeser  
- **Transisi masuk:** fade · **Teks layar:** -  
- **SFX:** - · **Musik:** groove jenaka masuk  

## S04 · 0:19.3–0:22.4 (3.0s)
> Serius? Terus, kami harus gimana?

- **Tujuan:** Reaksi lawan: buaya tergoda  
- **Setting:** Permukaan sungai  
- **Background:** BG_RIVER_SIDE_001  
- **Karakter (aset):** CHAR_BUAYA_001_CURIOUS in:slide_up idle:talk  
- **Ekspresi/aksi:** BUAYA: curious/muncul dari air  
- **Props/foreground/FX:** FX_SPLASH_001 in:fade out:fade  
- **Kamera:** medium · static (0)  
- **Gerak karakter:** Buaya naik dari air · **Gerak lingkungan:** Percikan air  
- **Transisi masuk:** fade · **Teks layar:** -  
- **SFX:** percikan@0.0s · **Musik:** groove  

## S05 · 0:22.4–0:29.6 (7.2s)
> Gampang. Berbaris yang rapi dari sini sampai seberang. Aku hitung satu-satu, biar jatahnya pas.

- **Tujuan:** Instruksi tipuan  
- **Setting:** Tepi sungai  
- **Background:** BG_RIVERBANK_001  
- **Karakter (aset):** CHAR_KANCIL_002_THINKING in:fade idle:talk  
- **Ekspresi/aksi:** KANCIL: thinking/menunjuk ke seberang  
- **Props/foreground/FX:** -  
- **Kamera:** medium · ken_burns (0.06)  
- **Gerak karakter:** Mantul kecil saat bicara · **Gerak lingkungan:** -  
- **Transisi masuk:** fade · **Teks layar:** -  
- **SFX:** - · **Musik:** groove  

## S06 · 0:29.6–0:38.7 (9.2s)
> Buaya-buaya itu langsung berjajar, dari tepi sini sampai tepi sana. Kancil melompat dari punggung ke punggung, sambil pura-pura menghitung.

- **Tujuan:** Aksi utama  
- **Setting:** Sungai dari samping, buaya berbaris  
- **Background:** BG_RIVER_SIDE_001  
- **Karakter (aset):** CHAR_BUAYA_002_ROW in:slide_up; CHAR_KANCIL_004_JUMPING in:fade idle:hover  
- **Ekspresi/aksi:** BUAYA: neutral/berbaris; KANCIL: happy/melompat  
- **Props/foreground/FX:** -  
- **Kamera:** wide · pan_right (0.12)  
- **Gerak karakter:** Kancil melayang/melompat ke kanan · **Gerak lingkungan:** Riak air  
- **Transisi masuk:** wipeleft · **Teks layar:** -  
- **SFX:** lompatan@1.2s · **Musik:** groove naik  

## S07 · 0:38.7–0:43.6 (4.9s)
> Satu... dua... tiga... empat... lima!

- **Tujuan:** Ritme komedi: hitungan  
- **Setting:** Sungai dari samping  
- **Background:** BG_RIVER_SIDE_001  
- **Karakter (aset):** CHAR_BUAYA_002_ROW; CHAR_KANCIL_004_JUMPING idle:hover  
- **Ekspresi/aksi:** KANCIL: playful/melompat sambil menghitung  
- **Props/foreground/FX:** -  
- **Kamera:** medium · push_in (0.1)  
- **Gerak karakter:** Lompat · **Gerak lingkungan:** -  
- **Transisi masuk:** cut · **Teks layar:** 1… 2… 3… 4… 5!  
- **SFX:** - · **Musik:** groove  
- **Catatan:** Angka muncul mengikuti hitungan bila memakai editor; renderer menampilkan satu kartu.

## S08 · 0:43.6–0:47.8 (4.2s)
> Hup! Kaki kecilnya mendarat di tanah seberang.

- **Tujuan:** Resolusi aksi  
- **Setting:** Tepi seberang  
- **Background:** BG_FAR_BANK_001  
- **Karakter (aset):** CHAR_KANCIL_001_NEUTRAL in:slide_down idle:bob  
- **Ekspresi/aksi:** KANCIL: neutral/mendarat  
- **Props/foreground/FX:** -  
- **Kamera:** medium · pull_out (0.1)  
- **Gerak karakter:** Turun lalu diam · **Gerak lingkungan:** -  
- **Transisi masuk:** fade · **Teks layar:** -  
- **SFX:** mendarat@0.4s · **Musik:** musik berhenti sejenak  

## S09 · 0:47.8–0:49.9 (2.1s)
> Lho? Dagingnya mana?

- **Tujuan:** Twist dari sudut buaya  
- **Setting:** Permukaan sungai  
- **Background:** BG_RIVER_SIDE_001  
- **Karakter (aset):** CHAR_BUAYA_003_SURPRISED in:pop idle:shake  
- **Ekspresi/aksi:** BUAYA: surprised/menoleh bingung  
- **Props/foreground/FX:** -  
- **Kamera:** close-up · push_in (0.15)  
- **Gerak karakter:** Getar kaget · **Gerak lingkungan:** -  
- **Transisi masuk:** fade · **Teks layar:** -  
- **SFX:** - · **Musik:** hit kecil  

## S10 · 0:49.9–0:53.6 (3.7s)
> Nggak ada daging hari ini. Makasih jembatannya!

- **Tujuan:** Punchline  
- **Setting:** Tepi seberang  
- **Background:** BG_FAR_BANK_001  
- **Karakter (aset):** CHAR_KANCIL_005_LAUGHING in:fade idle:talk out:slide_right  
- **Ekspresi/aksi:** KANCIL: laughing/tertawa lalu pergi  
- **Props/foreground/FX:** -  
- **Kamera:** medium · ken_burns (0.08)  
- **Gerak karakter:** Tertawa, keluar ke kanan · **Gerak lingkungan:** -  
- **Transisi masuk:** fade · **Teks layar:** -  
- **SFX:** - · **Musik:** groove kembali  

## S11 · 0:53.6–1:00.0 (6.4s)
> Buaya-buaya itu nggak kalah karena lemah. Mereka kalah... karena nggak pernah bertanya.

- **Tujuan:** Payoff / pesan moral  
- **Setting:** Sungai senja  
- **Background:** BG_RIVER_SIDE_001  
- **Karakter (aset):** CHAR_BUAYA_002_ROW  
- **Ekspresi/aksi:** BUAYA: confused/masih berbaris  
- **Props/foreground/FX:** -  
- **Kamera:** wide · pull_out (0.12)  
- **Gerak karakter:** - · **Gerak lingkungan:** Cahaya senja  
- **Transisi masuk:** fadeblack · **Teks layar:** Yang menang: yang bertanya  
- **SFX:** - · **Musik:** resolusi hangat  
