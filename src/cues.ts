import durasiVo from "../tools/durasi_vo.json";
import dialog from "../tools/dialog.json";
import { SCENES } from "./fla";

// Semua frame di file ini memakai WAKTU FLA (frame lokal timeline scene di One_For_All_Aset.fla).
// Pemetaan ke waktu video (hold saat dialog + percepatan bagian tanpa dialog) dihitung di bawah.

export const FPS = 24;
const JEDA = 4; // jeda antar baris dialog (frame)

type Baris = { id: string; at?: number }; // at = frame FLA tempat baris mulai (pose berganti)
type Sfx = { f?: number; setelah?: string; src: string; vol: number; trim?: number; len?: number; loop?: boolean };
type Percepat = { dari: number; sampai: number; kali: number };
// Musik latar per suasana (M01–M09 sheet Audio). diam = jeda komedi (musik berhenti sejenak).
export type Musik = { src: string; vol: number; dari?: number; sampai?: number; diam?: { f?: number; setelah?: string; len: number }[] };
export type SceneCfg = {
  nama: string;
  baris: Baris[];
  sfx: Sfx[];
  musik: Musik[];
  percepat?: Percepat[]; // hanya di bagian tanpa dialog
  akhirDialog?: number; // dialog harus selesai sebelum frame FLA ini (default durasi - 8)
  tahanDi?: number; // frame FLA tempat sisa durasi (agar total 5040) ditahan
};

const ambience = (src: string, vol: number): Sfx => ({ f: 0, src, vol, loop: true });

export const CFG: SceneCfg[] = [
  {
    nama: "Opening", baris: [], musik: [{ src: "ov_M01", vol: 0.3 }],
    sfx: [ambience("aliran_air", 0.18), ambience("burung.wav", 0.25), ambience("angin.wav", 0.1), { f: 48, src: "whoosh", vol: 0.5 }, { f: 239, src: "whoosh_juga", vol: 0.5 },
      { f: 274, src: "masuk_tong", vol: 0.8 }, { f: 334, src: "whoosh_cepet", vol: 0.4 }],
  },
  {
    nama: "Scene_1", musik: [{ src: "ov_M02", vol: 0.16 }],
    baris: [{ id: "s1_01", at: 214 }, { id: "s1_02", at: 270 }, { id: "s1_03", at: 440 }, { id: "s1_04" }, { id: "s1_05" }, { id: "s1_06" }],
    sfx: [{ f: 0, src: "jalan", vol: 0.35, len: 170 }, ambience("aliran_air", 0.1), ambience("burung.wav", 0.18), ambience("angin.wav", 0.08), { f: 196, src: "ancang_whoosh", vol: 0.45, trim: 72, len: 30 },
      { f: 214, src: "whoosh", vol: 0.6 }, { f: 260, src: "masuk_semak", vol: 0.8 }, { setelah: "s1_06", src: "iringan_comedi1", vol: 0.55 }],
  },
  {
    nama: "Scene_2", musik: [{ src: "ov_M03", vol: 0.2, sampai: 408 }], // berhenti saat tumpukan sampah & mendung
    baris: [{ id: "s2_01", at: 116 }, { id: "s2_02", at: 200 }, { id: "s2_03", at: 336 }],
    percepat: [{ dari: 150, sampai: 196, kali: 1.5 }, { dari: 256, sampai: 330, kali: 1.6 }],
    sfx: [ambience("aliran_air", 0.1), ambience("angin.wav", 0.12), { f: 62, src: "whoosh_cepet", vol: 0.6 }, { f: 108, src: "masuk_semak", vol: 0.8 },
      { f: 112, src: "ketawa_anak", vol: 0.7 }, { f: 120, src: "ketawa_kecil", vol: 0.35, len: 72 },
      { f: 300, src: "buka_tas", vol: 0.6, len: 40 }, { f: 440, src: "whoosh_cepet", vol: 0.6 }, { f: 489, src: "masuk_semak", vol: 0.8 }],
  },
  {
    nama: "Scene_3", musik: [{ src: "ov_M04", vol: 0.16, diam: [{ setelah: "s3_05", len: 40 }] }],
    baris: [{ id: "s3_01", at: 30 }, { id: "s3_02", at: 240 }, { id: "s3_03", at: 462 }, { id: "s3_04" }, { id: "s3_05" }],
    percepat: [{ dari: 140, sampai: 212, kali: 1.5 }, { dari: 400, sampai: 452, kali: 1.5 }],
    sfx: [ambience("aliran_air", 0.1), { f: 210, src: "bel_sekolah", vol: 0.3 }, { setelah: "s3_05", src: "jangkrik", vol: 0.6 }, { f: 640, src: "guruh_hujan", vol: 0.35, trim: 24, len: 96 }],
  },
  {
    nama: "Scene_4", musik: [{ src: "ov_M05", vol: 0.13, dari: 190 }],
    baris: [{ id: "s4_01", at: 256 }, { id: "s4_02" }, { id: "s4_03", at: 386 }, { id: "s4_04", at: 448 }],
    percepat: [{ dari: 0, sampai: 190, kali: 1.6 }],
    sfx: [ambience("hujan_deras", 0.45), { f: 0, src: "guruh_hujan", vol: 0.4, loop: true }, { f: 0, src: "air_dateng", vol: 0.45, loop: true },
      { f: 172, src: "es_pintu_buka.wav", vol: 0.7, len: 28 }, { f: 192, src: "es_langkah_air.wav", vol: 0.45, len: 48 },
      { f: 448, src: "cipratan_air", vol: 0.8 }, { f: 530, src: "cipratan_air", vol: 0.8 }, { f: 560, src: "cipratan_air", vol: 0.6 }],
  },
  {
    nama: "Scene_5", musik: [{ src: "ov_M06", vol: 0.18, diam: [{ setelah: "s5_02", len: 36 }, { f: 540, len: 60 }] }],
    // s5_04: pendayung memperkenalkan diri saat perahu tiba
    baris: [{ id: "s5_01", at: 210 }, { id: "s5_02", at: 340 }, { id: "s5_03", at: 600 }, { id: "s5_04", at: 716 }],
    // 0-196 = Raka keluar pintu ke teras: 1.3x (dulu 2.2x terasa melompat dari kamar)
    percepat: [{ dari: 0, sampai: 196, kali: 1.3 }, { dari: 420, sampai: 528, kali: 2.4 }, { dari: 680, sampai: 792, kali: 2.4 }],
    sfx: [ambience("air_lewat", 0.4), ambience("hujan_deras", 0.28), { f: 544, src: "cup_jatuh", vol: 0.8, len: 24 }, { setelah: "s5_02", src: "jangkrik", vol: 0.5 }, { f: 700, src: "ov_dayung.wav", vol: 0.35 }],
  },
  {
    nama: "Scene_6", akhirDialog: 616,
    musik: [{ src: "ov_M02", vol: 0.12, sampai: 384, diam: [{ setelah: "s6_03", len: 30 }] }, { src: "ov_M07", vol: 0.18, dari: 384 }],
    baris: [{ id: "s6_01", at: 24 }, { id: "s6_02" }, { id: "s6_03", at: 231 }, { id: "s6_04" }, { id: "s6_05", at: 384 }, { id: "s6_06" }, { id: "s6_07" }, { id: "s6_08" }],
    sfx: [ambience("aliran_air", 0.3), ambience("hujan_deras", 0.24), { f: 0, src: "ov_dayung.wav", vol: 0.5 }, { f: 22, src: "ov_dayung.wav", vol: 0.4 }, { f: 40, src: "ov_perahu.wav", vol: 0.5 },
      { f: 170, src: "cipratan_air", vol: 0.7 }, { f: 214, src: "ov_perahu.wav", vol: 0.6 }, { setelah: "s6_03", src: "ov_rimshot.wav", vol: 0.5 },
      { setelah: "s6_03", src: "ov_perahu.wav", vol: 0.6 }],
  },
  {
    nama: "Scene_7", akhirDialog: 478, musik: [{ src: "ov_M08", vol: 0.2 }],
    baris: [{ id: "s7_01", at: 200 }, { id: "s7_02", at: 250 }, { id: "s7_03" }, { id: "s7_04", at: 300 }, { id: "s7_05", at: 372 }, { id: "s7_06", at: 404 }],
    percepat: [{ dari: 0, sampai: 144, kali: 1.4 }],
    sfx: [ambience("aliran_air", 0.18), ambience("burung.wav", 0.22), ambience("angin.wav", 0.07), { f: 0, src: "jalan_dirumput", vol: 0.25, len: 144 }, { f: 144, src: "jalan", vol: 0.3, len: 46 },
      { f: 20, src: "ov_karung.wav", vol: 0.5 }, { f: 70, src: "ov_karung.wav", vol: 0.45 }, { f: 118, src: "ov_karung.wav", vol: 0.5 },
      { f: 334, src: "whoosh", vol: 0.5 }, { f: 367, src: "masuk_tong", vol: 0.9 }, { f: 369, src: "ov_pluk.wav", vol: 0.4 }, { f: 372, src: "ov_sorak_anak.wav", vol: 0.45 }, { f: 374, src: "ov_tepuk_anak.wav", vol: 0.55 }],
  },
  { nama: "Kartu_Akhir", baris: [], tahanDi: 90, musik: [{ src: "ov_M09", vol: 0.3 }], sfx: [ambience("aliran_air", 0.12), ambience("burung.wav", 0.16)] },
];

export const vo = (id: string) => Math.ceil((durasiVo as Record<string, number>)[id] * FPS);
export const TOKOH: Record<string, string> = Object.fromEntries(dialog.map((d) => [d.id, d.tokoh]));
export const TEKS: Record<string, string> = Object.fromEntries(dialog.map((d) => [d.id, d.teks]));

// ---- Pemetaan waktu ----
// Segmen: video [o, o+ol) <- FLA [a, a+al). Hold: al = 0. Percepat: al = ol * kali.
type Seg = { o: number; ol: number; a: number; al: number };
export type Rencana = { durasi: number; segs: Seg[]; baris: { id: string; mulai: number; len: number }[]; keVideo: (fla: number) => number };

const bangunSegs = (dur: number, holds: Map<number, number>, percepat: Percepat[]): Seg[] => {
  const titik = new Set<number>([0, dur, ...holds.keys(), ...percepat.flatMap((p) => [p.dari, p.sampai])]);
  const xs = [...titik].filter((x) => x >= 0 && x <= dur).sort((a, b) => a - b);
  const segs: Seg[] = [];
  let o = 0;
  for (let i = 0; i < xs.length; i++) {
    const h = holds.get(xs[i]);
    if (h) { segs.push({ o, ol: h, a: xs[i], al: 0 }); o += h; }
    if (i === xs.length - 1) break;
    const a = xs[i], al = xs[i + 1] - a;
    const p = percepat.find((q) => a >= q.dari && a < q.sampai);
    const ol = Math.round(al / (p ? p.kali : 1));
    segs.push({ o, ol, a, al });
    o += ol;
  }
  return segs;
};

const keVideoDari = (segs: Seg[]) => (fla: number) => {
  // frame FLA -> frame video (awal kemunculan); hold di titik itu diletakkan SEBELUM frame tsb
  for (const s of segs) if (s.al > 0 && fla >= s.a && fla < s.a + s.al) return s.o + Math.round(((fla - s.a) / s.al) * s.ol);
  return segs[segs.length - 1].o + segs[segs.length - 1].ol;
};

export const rencana = (cfg: SceneCfg, isi = 0): Rencana => {
  const dur = SCENES[cfg.nama].durasi;
  const holds = new Map<number, number>();
  let segs = bangunSegs(dur, holds, cfg.percepat ?? []);
  let akhir = -JEDA;
  const out: Rencana["baris"] = [];
  for (const b of cfg.baris) {
    const len = vo(b.id);
    let mulai = akhir + JEDA;
    if (b.at !== undefined) {
      const kv = keVideoDari(segs)(b.at);
      if (kv < mulai) { // dialog sebelumnya belum selesai: tahan pose tepat sebelum pose baru
        holds.set(b.at, (holds.get(b.at) ?? 0) + (mulai - kv));
        segs = bangunSegs(dur, holds, cfg.percepat ?? []);
      }
      mulai = keVideoDari(segs)(b.at);
    }
    out.push({ id: b.id, mulai, len });
    akhir = mulai + len;
  }
  // dialog terakhir harus selesai sebelum batas akhir scene
  const batas = cfg.akhirDialog ?? dur - 8;
  const kvBatas = keVideoDari(segs)(batas);
  if (isi > 0 && cfg.tahanDi !== undefined) {
    holds.set(cfg.tahanDi, (holds.get(cfg.tahanDi) ?? 0) + isi);
    segs = bangunSegs(dur, holds, cfg.percepat ?? []);
  }
  if (akhir > kvBatas) {
    holds.set(batas, (holds.get(batas) ?? 0) + (akhir - kvBatas));
    segs = bangunSegs(dur, holds, cfg.percepat ?? []);
  }
  const last = segs[segs.length - 1];
  return { durasi: last.o + last.ol, segs, baris: out, keVideo: keVideoDari(segs) };
};

// frame video -> frame FLA (pecahan boleh; tween menanganinya)
export const keFla = (r: Rencana, f: number) => {
  for (const s of r.segs) if (f >= s.o && f < s.o + s.ol) return s.al === 0 ? Math.max(0, s.a - 1) : s.a + ((f - s.o) / s.ol) * s.al;
  return SCENES_DUR_TERAKHIR(r);
};
const SCENES_DUR_TERAKHIR = (r: Rencana) => { const s = r.segs[r.segs.length - 1]; return s.a + s.al - 1; };

// Target tracker: 5040 frame. Kekurangan diisi dengan menahan kartu pesan akhir lebih lama.
const awal = CFG.map((c) => rencana(c));
const kurang = 5040 - awal.reduce((n, r) => n + r.durasi, 0);
export const RENCANA = CFG.map((c, i) => ({ cfg: c, r: c.tahanDi !== undefined && kurang > 0 ? rencana(c, kurang) : awal[i] }));
export const TOTAL = RENCANA.reduce((n, x) => n + x.r.durasi, 0);
