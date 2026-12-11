// Jalankan dari proyek setelah render. Membuat data timeline untuk rakit_fla.jsfl.
const {transformSync} = require("esbuild");
const {readFileSync, writeFileSync, mkdirSync} = require("node:fs");
const path = require("node:path");
const {spawnSync} = require("node:child_process");
const {createRequire} = require("node:module");

function load(filename, imports = {}) {
  const source = path.join(__dirname, "../src", filename);
  const localRequire = createRequire(source);
  const {code} = transformSync(readFileSync(source, "utf8"), {loader: filename.split(".").at(-1), format: "cjs"});
  const built = {exports: {}};
  new Function("require", "module", "exports", code)(name => imports[name] ?? localRequire(name), built, built.exports);
  return built.exports;
}
const fla = load("fla.tsx");
const {spring} = require("remotion");
const kartu = load("KartuWarga.tsx");
const {WARGA} = kartu;
const {SCENES, elemenPada, jalan, latarLama, hidup} = fla;
const cues = load("cues.ts", {"./fla": fla});
const {RENCANA, TOTAL, keFla, TOKOH, TEKS} = cues;
const {iris, mulutPada, kameraPada} = load("OneForAll.tsx", {"./fla": fla, "./cues": cues, "./KartuWarga": kartu});

// Iris: tiap jari-jari jadi satu SVG hitam 1920x1080 berlubang lingkaran (subpath berlawanan arah = lubang).
const irisAset = (r) => {
  const n = `FX_Iris_${Math.round(r)}.svg`, cx = 960, cy = 561.6;
  // tepi lembut seperti video (OneForAll.tepiLembut): gradien radial transparan -> hitam di r-50..r+10
  const isi = r < 1 ? `<path fill="#000" d="M0 0H1920V1080H0Z"/>`
    : `<defs><radialGradient id="i" cx="${cx}" cy="${cy}" r="${r + 10}" gradientUnits="userSpaceOnUse">` +
      `<stop offset="${(Math.max(0, r - 50) / (r + 10)).toFixed(3)}" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000"/></radialGradient></defs>` +
      `<rect width="1920" height="1080" fill="url(#i)"/>`;
  writeFileSync(path.join("public/aset", n), `<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">${isi}</svg>`);
  return n;
};
const kunci = (n, elemen) => {
  const keys = [];
  let previous;
  for (let i = 0; i < n; i++) {
    const elements = elemen(i), snapshot = JSON.stringify(elements);
    if (snapshot !== previous) keys.push({i, elements});
    previous = snapshot;
  }
  return keys;
};
// Kunci FLA: suasana (air, hujan, burung, daun, sampah) tiap 8 frame, tokoh & benda tiap 4 frame:
// FLA tetap bergerak tapi tidak belasan ribu kunci (perakitan di Animate lama & C: sempit).
const SUASANA = new Set(["Arus_Sungai", "Sampah_Sungai", "Burung", "Daun", "Hujan", "Air_Depan", "Sampah_Hanyut", "Sampah_Hanyut_Dekat"]);
const langkah = (layer) => SUASANA.has(layer.nama) ? 8 : 4;
if (TOTAL !== 5040) throw new Error("Durasi revisi harus 5.040 frame");
const out = path.resolve("out");
mkdirSync(path.join(out, "audio_animate"), {recursive: true});

let start = 0;
const scenes = RENCANA.map(({cfg, r}) => {
  const layers = SCENES[cfg.nama].layers.map(layer => ({name: layer.nama, mask: layer.tipe === "mask", parent: layer.induk,
    keys: kunci(r.durasi, i => {
      const f = keFla(r, i);
      // ikut tukar frame siklus jalan + gerak suasana waktu video (kunci tiap 4 frame)
      const els = hidup(cfg.nama, layer, i, jalan(layer, f, elemenPada(layer, f)).els, r.durasi, langkah(layer), mulutPada(r, i - i % langkah(layer))[layer.nama] ?? "", kameraPada(cfg.nama, r, i - i % 4));
      const pudar = latarLama(layer, f); // latar lama memudar di atas latar baru
      // kotak warna tak punya alpha di JSFL, jadi hanya simbol yang ikut memudar
      return pudar ? [...els, ...hidup(cfg.nama, layer, i, pudar.els, r.durasi, langkah(layer), "", kameraPada(cfg.nama, r, i - i % 4)).filter(e => "n" in e).map(e => ({...e, a: (e.a ?? 1) * pudar.o}))] : els;
    })}));
  const irisKeys = kunci(r.durasi, i => {
    const c = iris(cfg.nama, i, r.durasi);
    return c ? [{n: irisAset(parseFloat(c.slice(7))), m: [1, 0, 0, 1, 0, 0]}] : [];
  });
  if (irisKeys.some(k => k.elements.length)) layers.unshift({name: "Iris", mask: false, parent: null, keys: irisKeys});
  if (cfg.nama === "Kartu_Akhir") {
    const keys = Array.from({length: r.durasi}, (_, i) => ({
      i,
      elements: WARGA.filter(c => i > c.tunda).map((c, j) => {
        const p = spring({frame: i - c.tunda, fps: 24, config: {damping: 9, stiffness: 120, mass: 0.7}});
        const wave = Math.sin(i / 24 * Math.PI * 1.2 + j);
        const x = (1 + (1 - p) * 0.25) * (1 - 0.006 * wave) * c.s * (c.balik ? -1 : 1);
        const y = p * (1 + 0.012 * wave) * c.s;
        return {n: c.src, a: Math.min(1, p*2), m: [x, 0, 0, y, c.x-c.w*x/2, 1052-c.h*y+(1-Math.min(p, 1))*40]};
      }),
    }));
    layers.splice(layers.findIndex(l => l.name === "Pesan") + 1, 0, {name: "Warga", mask: false, parent: null, keys});
  }
  const audio = `audio_animate/${cfg.nama}.wav`;
  const frame = start;
  start += r.durasi;
  return {name: cfg.nama, duration: r.durasi, layers, audio, frame,
    subtitles: r.baris.map(b => ({start: b.mulai, end: b.mulai + b.len, text: `${TOKOH[b.id]}: ${TEKS[b.id]}`}))};
});

// FFmpeg lengkap di PATH (build bawaan Remotion minimal); audio diambil dari render revisi.
const ffmpeg = spawnSync("ffmpeg", ["-version"]).status === 0 ? "ffmpeg"
  : path.join(path.dirname(require.resolve("@remotion/compositor-win32-x64-msvc/package.json")), "ffmpeg.exe");
const video = require("node:fs").existsSync("out/one_for_all_revisi.mp4") ? "out/one_for_all_revisi.mp4" : "out/one_for_all.mp4";
for (const {frame, duration, audio} of scenes) {
  const result = spawnSync(ffmpeg, ["-y", "-v", "error", "-i", video,
    "-af", `aresample=48000,atrim=start_sample=${frame * 2000}:end_sample=${(frame+duration)*2000},asetpts=PTS-STARTPTS,aresample=44100`,
    "-map", "0:a:0", "-c:a", "pcm_s16le", path.join(out, audio)], {stdio: "inherit"});
  if (result.status !== 0) throw result.error ?? new Error(audio);
}
writeFileSync(path.join(out, "timeline_animate.json"), JSON.stringify(scenes));
