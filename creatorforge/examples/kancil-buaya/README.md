# Contoh proyek: Kancil & Buaya (format referensi)

Proyek contoh ini menunjukkan **format** setiap output CreatorForge untuk satu video fabel 60 detik (9:16, Shorts/TikTok/Reels). Proyek berhenti tepat sebelum Stage 12: voice-over, gambar final, video, subtitle, dan thumbnail belum ada.

Penting:
- `01_research/research_report.md` dan `02_concepts/` adalah **contoh format**. Tidak ada angka tren, volume, atau views yang diklaim; semua skor adalah ilustrasi penilaian editorial.
- Prompt di `05_visual/asset_manifest.json` adalah prompt nyata yang siap dipakai, tetapi **gambarnya belum dibuat**.
- Cerita Kancil & Buaya adalah cerita rakyat (domain publik); naskah di sini adalah adaptasi baru.

Isi:
| Folder | Isi |
|---|---|
| `project.json` | keputusan yang sudah diambil + status gate |
| `01_research/` | contoh laporan riset (format & label data) |
| `02_concepts/` | 5 konsep A–E + skor editorial (ilustrasi) |
| `03_script/` | Clean Script, ElevenLabs Ready Script (multi-speaker), Voice Direction Notes, laporan humanizer |
| `05_visual/` | Visual Style Bible, Character Bible, asset manifest (16 aset) |
| `07_storyboard/` | storyboard.json (render plan, timing estimasi), storyboard.md, shotlist.csv |
| `11_publishing/` | seo.json + publishing_kit.md |

Mencoba pipeline produksi tanpa biaya (dari root repository):
```
python3 tests/run_e2e.py           # salin contoh ke folder sementara, buat audio sintetis, sync, placeholder, render preview, QA
```
