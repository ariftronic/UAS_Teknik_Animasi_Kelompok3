# One For All: gap pekerjaan dan catatan serah terima

Proyek: `C:\Users\Arif\Documents\UAS Teknik Animasi 2D\remotion-one-for-all` (Remotion 4.0.548, 1920x1080, 24 fps, 5040 frame = 3:30).
Hasil akhir: `out/one_for_all.mp4` (master), `out/one_for_all_final_1080p.mp4` (15 MB, untuk dikirim).

## A. Tugas yang terhenti: FLA lengkap (belum ada hasil)
Sudah: isi FLA diekstrak ke folder sementara. Belum ada file FLA baru yang ditulis.

Fakta teknis untuk yang melanjutkan:
- FLA sumber: `Kelompok 3/UTS Teknik Animasi 2D/Aset_Arif/One_For_All_Aset.fla`. Jangan diubah; kerjakan di salinan.
- Zip-nya rusak: central directory error "Bad magic number". Entri hanya bisa dibaca lewat local file header (lihat `tools/fla_ke_json.py`, fungsi `baca_entri`). Banyak entri memakai flag 0x0802 (data descriptor).
- Semua scene ada di `DOMDocument.xml` (sekitar 2,3 MB) sebagai `DOMTimeline`: Opening 360, Scene_1 720, Scene_2 600, Scene_3 672, Scene_4 648, Scene_5 792, Scene_6 648, Scene_7 480, Kartu_Akhir 120 frame.
- Aset di library berupa SVG yang diimpor (`LIBRARY/<nama>.svg Assets/Layer 1/...`).
- Timing video beda dari FLA. Pemetaannya per scene ada di `src/cues.ts` lewat `rencana()` / `RENCANA`: hold sebelum pose saat dialog belum selesai, percepatan di bagian tanpa dialog, dan kartu akhir ditahan sampai total 5040. Fungsi `keVideo` (FLA ke video) dan `keFla` (video ke FLA) bisa dipakai untuk menggeser keyframe.
- Daftar posisi VO, SFX dan musik per scene ada di `src/cues.ts` (`CFG`). Penempatan final di video dihitung `src/OneForAll.tsx`. File audio: `public/vo/*.mp3`, `public/sfx/*`, `public/musik/ov_M01..M09.wav`.
- **Risiko terbesar:** format penyimpanan suara di XFL (`DOMSoundItem` dan file `bin/*.dat`) belum diteliti. Menulisnya manual ke XML rawan membuat FLA tidak bisa dibuka.
  **Saran:** pakai JSFL yang dijalankan di dalam Adobe Animate (`document.importFile` untuk audio, lalu set `soundName` dan `soundSync` di frame layer suara), sehingga Animate sendiri yang menulis formatnya.
- Yang tidak bisa dipindah ke FLA tanpa dikerjakan ulang manual:
  - napas dan gerak bicara tokoh (`gerakLayer` di `src/fla.tsx`);
  - subtitle (bisa dijadikan layer teks);
  - tokoh di kartu akhir (`src/KartuWarga.tsx`; posisi dan pose tercatat di sana);
  - kredit audio di kartu akhir.

## B. Gap pada video yang sudah jadi
1. **Audio belum didengar oleh manusia.** Kerasnya hanya diukur: total -18,5 LUFS; Opening lebih pelan, -24,5 LUFS. Sambungan loop musik pendek M01 (15 dtk) dan M04 (19 dtk) mungkin terdengar.
2. **Tidak ada lip-sync.** Pose mulut tidak ada di aset, jadi bicara hanya ditandai bob dan squash. Kandidat aset: `Documents/Kuliah/Semester 3/Teknik Animasi 2D/visemes.fla` (belum dibuka).
3. **VO memakai TTS** (edge-tts: Ardi dan Gadis, pitch diatur per tokoh), bukan rekaman suara anggota kelompok.
4. **Aset yang tidak ada** sehingga dipakai pose terdekat: piyama Raka, pelampung Dika, pendayung dewasa, tas sekolah Raka.
5. **Durasi scene beda dari timecode naskah** karena dialog lebih panjang dari slot (kira-kira S5 23 dtk, S6 33 dtk, S7 27 dtk). Total tetap 3:30.
6. **Usulan di sheet "Revisi Naskah"** (`Produksi_One_For_All.xlsx`) belum diterapkan; statusnya masih "Usulan".
7. **Mask simbol** di Remotion hanya mendukung skala dan geser, tanpa rotasi. Untuk FLA ini cukup, tapi perlu dicek kalau mask diubah.
8. **Disk C: hampir penuh** (sekitar 3 GB kosong). Render Remotion butuh sekitar 0,5–1 GB sementara dan sempat gagal karena ENOSPC.

## C. Lisensi audio
Musik dan SFX dari Openverse: 13 file CC0 dan 3 file CC BY (tyops, Kevin MacLeod, kjartan_abel).
Kredit wajib tampil di kartu akhir (sudah ada di video) dan tercatat lengkap di `KREDIT_AUDIO.txt`.

## D. Perintah penting
- Render: `npx remotion render OneForAll out/one_for_all.mp4 --codec=h264 --audio-codec=aac`
- Buat ulang VO: `PYTHONUTF8=1 python tools/buat_vo.py`
- Pasang ulang audio Openverse: `python tools/pasang_openverse.py <folder_unduhan>`
- Baca ulang FLA ke JSON: `PYTHONUTF8=1 python tools/fla_ke_json.py`
