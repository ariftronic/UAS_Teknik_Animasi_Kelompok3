# Edukasi Sampah One For All

Animasi Kelompok 3, Kelas B. Komposisi utama `OneForAll`, 1920 × 1080 piksel, 24 fps, 5.040 frame.

## Render dengan Node.js dan npm

Jalankan dari folder yang berisi `package.json`.

```sh
npm ci
npm run render
```

Master tersimpan di `out/one_for_all.mp4`. Untuk merender cuplikan dialog, jalankan `npx remotion render src/index.ts OneForAll out/cuplikan.mp4 --frames=640-687`. Render memakai audio siap pakai di `public/vo`. Teks subtitle berasal dari `tools/dialog.json`. Daftar atribusi musik dan efek suara tersedia di `KREDIT_AUDIO.txt`.

## Adobe Animate

Dengan FFmpeg tersedia di PATH, jalankan `node tools/siapkan_animate.cjs out/one_for_all.mp4` untuk menyiapkan timeline dan mengekstrak audio master per adegan. Skrip perakitan `tools/rakit_fla.jsfl` memakai dokumen dasar `out/One_For_All_Sumber_Pulih.fla` dari proyek produksi.

Untuk mengirim perintah JSFL ke Animate yang sedang terbuka dan membaca hasilnya di terminal, pakai `python tools/animate_cli.py info`, `eval "<ekspresi>"`, `run <skrip.jsfl>` (panggil `log(x)` untuk mengirim baris balik), atau `png <scene> <frame> <file.png>`. Animate tetap meminta konfirmasi "Open JSFL File" sebelum skrip berjalan.
