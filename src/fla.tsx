import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame } from "remotion";
import raw from "./fla_revisi.json";
import siklus from "./siklus_jalan.json";

// Pemutar timeline Adobe Animate (hasil tools/fla_ke_json.py): keyframe, classic tween
// dengan easing, shape tween persegi, dan layer mask — persis seperti di FLA.

type Sym = { n: string; m: number[]; p: number[]; a?: number };
type Shp = { rect: number[]; warna: string };
type El = Sym | Shp;
type Frame = { i: number; d: number; tw: string | null; ease: number; el: El[] };
type Layer = { nama: string; tipe: string; induk: number | null; frames: Frame[] };
export const SCENES = raw.scenes as unknown as Record<string, { durasi: number; layers: Layer[] }>;
export const UKURAN = raw.ukuran as unknown as Record<string, [number, number]>;

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
const lerpSudut = (a: number, b: number, t: number) => {
  let d = b - a;
  while (d > Math.PI) d -= 2 * Math.PI;
  while (d < -Math.PI) d += 2 * Math.PI;
  return a + d * t;
};

// Easing classic tween Animate: -100 = ease in, +100 = ease out (campuran linear & kuadrat).
export const easeAnimate = (t: number, ease: number) => {
  const k = ease / 100;
  return k >= 0 ? (1 - k) * t + k * (1 - (1 - t) * (1 - t)) : (1 + k) * t - k * t * t;
};

export const titik = (m: number[], p: number[]) => [m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5]];

// Interpolasi seperti Animate: posisi titik transformasi, skala, dan rotasi tiap sumbu.
const tweenMatrix = (s: Sym, e: Sym, t: number): number[] => {
  const [a0, b0, c0, d0] = s.m, [a1, b1, c1, d1] = e.m;
  const sx = lerp(Math.hypot(a0, b0), Math.hypot(a1, b1), t);
  const sy = lerp(Math.hypot(c0, d0), Math.hypot(c1, d1), t);
  const rx = lerpSudut(Math.atan2(b0, a0), Math.atan2(b1, a1), t);
  const ry = lerpSudut(Math.atan2(-c0, d0), Math.atan2(-c1, d1), t);
  const P0 = titik(s.m, s.p), P1 = titik(e.m, e.p);
  const p = [lerp(s.p[0], e.p[0], t), lerp(s.p[1], e.p[1], t)];
  const a = sx * Math.cos(rx), b = sx * Math.sin(rx), c = -sy * Math.sin(ry), d = sy * Math.cos(ry);
  return [a, b, c, d, lerp(P0[0], P1[0], t) - (a * p[0] + c * p[1]), lerp(P0[1], P1[1], t) - (b * p[0] + d * p[1])];
};

// Elemen layer pada frame f (sudah ditween bila keyframe-nya bertween).
export const elemenPada = (layer: Layer, f: number): El[] => {
  const idx = layer.frames.findIndex((k) => f >= k.i && f < k.i + k.d);
  if (idx < 0) return [];
  const k = layer.frames[idx];
  const next = layer.frames[idx + 1];
  if (!k.tw || !next || next.i !== k.i + k.d || next.el.length !== k.el.length) return k.el;
  const progress = (f - k.i) / k.d;
  const t = layer.nama === "Mask_Judul" || layer.nama === "Mask_Transisi"
    ? progress * progress * (3 - 2 * progress)
    : easeAnimate(progress, k.ease);
  return k.el.map((s, j) => {
    const e = next.el[j];
    if ("rect" in s && "rect" in e) return { ...s, rect: s.rect.map((v, q) => lerp(v, e.rect[q], t)) };
    if ("n" in s && "n" in e) return { ...s, m: tweenMatrix(s, e, t), a: lerp(s.a ?? 1, e.a ?? 1, t) };
    return s;
  });
};

const css = (m: number[]) => `matrix(${m.join(",")})`;

const Elemen: React.FC<{ el: El }> = ({ el }) => {
  if ("rect" in el) {
    const [x, y, w, h] = el.rect;
    return <div style={{ position: "absolute", left: x, top: y, width: w, height: h, background: el.warna }} />;
  }
  const base: React.CSSProperties = { position: "absolute", left: 0, top: 0, transformOrigin: "0 0", transform: css(el.m), opacity: el.a ?? 1 };
  if (el.n === "Layar_Hitam") return <div style={{ ...base, width: 1920, height: 1080, background: "#000" }} />;
  return <Img src={staticFile("aset/" + el.n)} style={base} />;
};

// Mask layer -> CSS clip/mask pada kontainer layer anak.
const gayaMask = (els: El[]): React.CSSProperties => {
  if (els.length === 0) return { opacity: 0 }; // mask kosong = konten tak terlihat (perilaku Animate)
  const el = els[0];
  if ("rect" in el) {
    const [x, y, w, h] = el.rect;
    return { clipPath: `polygon(${x}px ${y}px, ${x + w}px ${y}px, ${x + w}px ${y + h}px, ${x}px ${y + h}px)` };
  }
  // shortcut: mask simbol hanya mendukung skala+geser (tanpa rotasi); cukup untuk mask gelas opening
  const [a, , , d, tx, ty] = el.m;
  const url = `url(${staticFile("aset/" + el.n)})`;
  const ukuran = UKURAN[el.n] ?? [1920, 1080];
  return {
    maskImage: url, WebkitMaskImage: url, maskRepeat: "no-repeat", WebkitMaskRepeat: "no-repeat",
    maskSize: `${ukuran[0] * a}px ${ukuran[1] * d}px`, WebkitMaskSize: `${ukuran[0] * a}px ${ukuran[1] * d}px`,
    maskPosition: `${tx}px ${ty}px`, WebkitMaskPosition: `${tx}px ${ty}px`,
  };
};

// Gerak tambahan (prinsip animasi) pada layer karakter: napas idle + bob/squash saat bicara.
// Pivot di kaki karakter supaya squash & stretch terasa menapak.
const gerakLayer = (els: El[], vf: number, bicara: number, fase: number): React.CSSProperties | undefined => {
  const el = els.find((e): e is Sym => "n" in e && e.n.startsWith("CHR_"));
  if (!el) return undefined;
  const [w, h] = UKURAN[el.n] ?? [300, 550];
  const [kx, ky] = titik(el.m, [w / 2, h]);
  const napas = Math.sin((vf / 24) * Math.PI * 0.9 + fase); // ~0.45 Hz
  // bicara = keras-pelan suara per frame (tools/amplitudo_vo.json), jadi diam saat jeda
  const sy = 1 + 0.006 * napas + bicara * 0.022;
  const sx = 1 - 0.004 * napas - bicara * 0.012; // volume tetap: melebar saat memendek
  return { transformOrigin: `${kx}px ${ky}px`, transform: `scale(${sx}, ${sy})` };
};

// Siklus jalan: saat pose berjalan berpindah tempat, frame langkah dipilih dari jarak tempuh
// (kaki tidak meluncur), plus naik-turun tiap langkah & goyang badan.
const SIKLUS = siklus as Record<string, string[]>;
export const jalan = (l: Layer, f: number, els: El[]): { els: El[]; gaya?: React.CSSProperties } => {
  const i = els.findIndex((e) => "n" in e && SIKLUS[e.n]);
  if (i < 0) return { els };
  const el = els[i] as Sym, lanjut = elemenPada(l, f + 0.5)[i] as Sym | undefined;
  if (!lanjut || !("n" in lanjut)) return { els };
  const vx = (lanjut.m[4] - el.m[4]) * 2, vy = (lanjut.m[5] - el.m[5]) * 2; // px per frame FLA
  if (Math.abs(vx) < 1.5 || Math.abs(vy) > Math.abs(vx)) return { els };
  const [w, h] = UKURAN[el.n] ?? [300, 550];
  const skala = Math.hypot(el.m[2], el.m[3]);
  const [kx, ky] = titik(el.m, [w / 2, h]);
  const fase = (((kx / (0.5 * h * skala)) % 1) + 1) % 1; // satu siklus = dua langkah (setengah tinggi tokoh per siklus)
  const frames = SIKLUS[el.n];
  const langkah = Math.abs(Math.sin(fase * 2 * Math.PI));
  // condong ke arah jalan (4°) + goyang tiap langkah, berporos di kaki; di matriks supaya ikut ke FLA
  const th = ((Math.sign(vx) * 4 + Math.sin(fase * 2 * Math.PI) * 2.5) * Math.PI) / 180, co = Math.cos(th), si = Math.sin(th);
  const [a, b, c, d, tx, ty] = el.m, dy = -langkah * 10 * skala;
  // pose 3/4 menghadap arah jalan (_S.svg menghadap kanan, dicerminkan saat ke kiri; tools/siklus_jalan.py)
  const fr = frames[Math.floor(fase * frames.length) % frames.length], sm = fr.replace(".svg", "_S.svg");
  // dicerminkan bila arah hadap (tanda a) tidak sesuai arah jalan; pose yang sudah dicerminkan (a < 0) tetap menghadap kiri
  const cermin = UKURAN[sm] && (vx < 0) === (a > 0) ? [-a, -b, a * w + tx, b * w + ty] : [a, b, tx, ty];
  const [a2, b2, tx2, ty2] = cermin;
  const baru = [...els];
  baru[i] = { ...el, n: UKURAN[sm] ? sm : fr,
    m: [co * a2 - si * b2, si * a2 + co * b2, co * c - si * d, si * c + co * d,
      co * (tx2 - kx) - si * (ty2 - ky) + kx, si * (tx2 - kx) + co * (ty2 - ky) + ky + dy] };
  return { els: baru };
};

// Gerak suasana di WAKTU VIDEO (vf), bukan waktu FLA: tetap hidup saat timeline FLA ditahan selama dialog.
// Dipakai juga oleh tools/siapkan_animate.cjs (langkah 4 = kunci tiap 4 frame di FLA, supaya perakitan tidak terlalu lama).
const geser = (els: El[], dx: number, dy: number): El[] =>
  els.map((e) => ("n" in e ? { ...e, m: [e.m[0], e.m[1], e.m[2], e.m[3], e.m[4] + dx, e.m[5] + dy] } : { ...e, rect: [e.rect[0] + dx, e.rect[1] + dy, e.rect[2], e.rect[3]] }));
const kamera = (els: El[], s: number, cx: number, cy: number): El[] =>
  els.map((e) => ("n" in e ? { ...e, m: [e.m[0] * s, e.m[1] * s, e.m[2] * s, e.m[3] * s, e.m[4] * s + cx * (1 - s), e.m[5] * s + cy * (1 - s)] }
    : { ...e, rect: [e.rect[0] * s + cx * (1 - s), e.rect[1] * s + cy * (1 - s), e.rect[2] * s, e.rect[3] * s] }));
const MENGAPUNG: Record<string, number> = { Perahu: 0, Pendayung: 0, Dika: 0, Raka: 0, Gelas: 1.3, Sedotan: 2.1, Kertas: 3.4, Bungkus: 4.6 };
const pudarkan = (els: El[], k: number): El[] => els.map((e) => ("n" in e ? { ...e, a: (e.a ?? 1) * k } : e));
// kam = [skala, geserX, geserY] kamera fokus ke tokoh yang bicara (kameraPada di OneForAll.tsx)
export const hidup = (scene: string, l: Layer, vf: number, els: El[], durasi: number, langkah = 2, mulut = "", kam?: number[]): El[] => {
  if (!els.length) return els;
  const t = vf - (vf % langkah); // on twos: gaya animasi 2D, sekaligus mengurangi kunci di FLA
  const ayun = (fase: number, amp: number) => Math.sin((t / 24) * Math.PI * 1.1 + fase) * amp; // ~0.55 Hz
  // S7 bebersih: sampah & air keruh sungai hilang perlahan sampai sungai bersih
  const u7 = Math.min(1, Math.max(0, (t / durasi - 0.05) / 0.5)), bersih = scene === "Scene_7" ? 1 - u7 * u7 * (3 - 2 * u7) : 1;
  // kedip ~4 frame tiap 3-5 detik, jadwal beda per layer (varian _Kedip.svg dari tools/kedip.py)
  const h = [...l.nama].reduce((a, c) => a * 31 + c.charCodeAt(0), 7) % 997;
  if ((t + h) % (80 + (h % 40)) < 4) els = els.map((e) => {
    if (!("n" in e) || !e.n.startsWith("CHR_")) return e;
    const k = e.n.replace(".svg", "_Kedip.svg");
    return UKURAN[k] ? { ...e, n: k } : e;
  });
  // lip-sync sederhana: mulut terbuka saat suara keras (varian _Bicara.svg dari tools/kedip.py)
  // lip-sync vokal: mulut = "A" | "I" | "U" | "E" | "O" (tools/mulut_vo.py), varian _M<vokal>.svg dari tools/kedip.py
  if (mulut) els = els.map((e) => {
    if (!("n" in e) || !e.n.startsWith("CHR_")) return e;
    const k = e.n.replace(".svg", `_M${mulut}.svg`);
    return UKURAN[k] ? { ...e, n: k } : e;
  });
  let out = els;
  if (l.nama === "Arus_Sungai") out = geser(els, -((t * 1.4) % 240), 0);
  else if (l.nama === "Sampah_Sungai") out = pudarkan(geser(els, -((t * 0.9) % 1920), ayun(1, 2)), bersih);
  else if (l.nama === "Sungai_Keruh") out = pudarkan(els, bersih);
  else if (l.nama === "Burung") out = geser(els.map((e) => ("n" in e ? { ...e, n: Math.floor(t / 4) % 2 ? "OVL_Burung_B.svg" : "OVL_Burung_A.svg" } : e)),
    ((t * 3.2) % 2600) - 300, ayun(0, 18));
  else if (l.nama === "Daun") out = geser(els, ((t * 5) % 2800) - 600, Math.sin(t / 19) * 45 + ((t * 5) % 2800) * 0.08);
  else if (scene === "Scene_5" || scene === "Scene_6") {
    if (l.nama === "Hujan") out = geser(els, -0.3 * (t % 240), (t * 26) % 240 - 240);
    else if (l.nama === "Air_Depan") out = geser(els, -((t * 1.2) % 160), ayun(0.6, 3));
    else if (l.nama === "Sampah_Hanyut") out = geser(els, ((t * 2.2) % 3400) - 1440, ayun(2, 4));
    else if (l.nama === "Sampah_Hanyut_Dekat") out = geser(els, ((t * 3 + 1700) % 3800) - 1850, ayun(3.5, 5));
    else if (l.nama in MENGAPUNG) {
      const el = els.find((e): e is Sym => "n" in e);
      // Raka hanya ikut terayun saat sudah di perahu (kaki di bawah lantai teras)
      if (l.nama !== "Raka" || (el && titik(el.m, [0, (UKURAN[el.n] ?? [0, 550])[1]])[1] >= 690))
        out = geser(els, 0, ayun(MENGAPUNG[l.nama], MENGAPUNG[l.nama] ? 4 : 5));
    }
  }
  if (l.nama === "Garis_Kejut") { // muncul hanya selama "KAN UDAH KUBILANG!" (alpha dari kameraPada), berdenyut tiap 2 frame
    const k = 1 + 0.05 * (Math.floor(t / 2) % 2);
    out = pudarkan(out.map((e) => {
      if (!("n" in e)) return e;
      const [w, h] = UKURAN[e.n] ?? [1000, 1000], cx = e.m[4] + (e.m[0] * w) / 2, cy = e.m[5] + (e.m[3] * h) / 2;
      return { ...e, m: [e.m[0] * k, e.m[1], e.m[2], e.m[3] * k, cx + (e.m[4] - cx) * k, cy + (e.m[5] - cy) * k] };
    }), kam?.[3] ?? 0);
  }
  if (l.nama === "Murid") { // kelas hidup: kepala A sesekali menoleh, kepala B mengangguk (langkah 8, berporos di leher)
    const t8 = vf - (vf % 8), p = t8 % 120;
    const sudut: Record<string, [number, number[]]> = {
      "OVL_Murid_Kepala_A.svg": [p < 40 ? -0.16 * Math.sin((p / 40) * Math.PI) : 0, [120, 150]],
      "OVL_Murid_Kepala_B.svg": [(p + 60) % 120 < 32 ? 0.09 * Math.sin((((p + 60) % 120) / 32) * 2 * Math.PI) : 0, [930, 160]],
    };
    out = out.map((e) => {
      if (!("n" in e) || !sudut[e.n] || !sudut[e.n][0]) return e;
      const [r, poros] = sudut[e.n], [px, py] = titik(e.m, poros), co = Math.cos(r), si = Math.sin(r), [a, b, c, d, tx, ty] = e.m;
      return { ...e, m: [co * a - si * b, si * a + co * b, co * c - si * d, si * c + co * d, co * (tx - px) - si * (ty - py) + px, si * (tx - px) + co * (ty - py) + py] };
    });
  }
  if (scene === "Scene_4") {
    if (l.nama === "Hujan_Jendela") out = geser(out, 0, (t * 16) % 120); // tegak saja: lebar pola pas menutup kaca
    if (l.nama === "Tirai") { // tirai mengembang tertiup angin: skala & miring kecil berporos di rel atas jendela
      const sx = 1 + 0.03 * Math.sin(t / 7) + 0.015 * Math.sin(t / 3.1), kx = 0.025 * Math.sin(t / 5.3), px = 1450, py = 175;
      out = out.map((e) => ("n" in e ? { ...e, m: [e.m[0] * sx + e.m[1] * kx, e.m[1], e.m[2] * sx + e.m[3] * kx, e.m[3],
        px + (e.m[4] - px) * sx + (e.m[5] - py) * kx, e.m[5]] } : e));
    }
  }
  if (scene === "Kartu_Akhir") { // kartu pesan, lalu kartu nama kelompok di tempat yang sama
    // sebanding durasi kartu (berubah ikut panjang dialog): pesan ~36%, sisanya nama kelompok sampai layar gelap
    const u = (a: number) => Math.min(1, Math.max(0, (t - a) / 14)), ganti = Math.round(durasi * 0.36);
    if (l.nama === "Pesan") out = pudarkan(out, 1 - u(ganti));
    if (l.nama === "Kelompok") out = pudarkan(out, u(ganti + 14));
  }
  if (kam && kam[0] > 1.0001) out = out.map((e) => ("n" in e
    ? { ...e, m: [e.m[0] * kam[0], e.m[1] * kam[0], e.m[2] * kam[0], e.m[3] * kam[0], e.m[4] * kam[0] + kam[1], e.m[5] * kam[0] + kam[2]] }
    : { ...e, rect: [e.rect[0] * kam[0] + kam[1], e.rect[1] * kam[0] + kam[2], e.rect[2] * kam[0], e.rect[3] * kam[0]] }));
  return out;
};

// Latar yang berganti di tengah scene (mis. kilas balik ke kelas) memudar, tidak loncat.
const PUDAR = 14;
export const latarLama = (l: Layer, f: number): { els: El[]; o: number } | null => {
  if (!l.nama.startsWith("BG")) return null;
  const idx = l.frames.findIndex((k) => f >= k.i && f < k.i + k.d);
  if (idx <= 0 || f - l.frames[idx].i >= PUDAR) return null;
  const lama = l.frames[idx - 1].el, kini = l.frames[idx].el;
  if (!lama.length || !kini.length || JSON.stringify(lama) === JSON.stringify(kini)) return null;
  const t = (f - l.frames[idx].i) / PUDAR;
  return { els: lama, o: 1 - t * t * (3 - 2 * t) };
};

export const FlaScene: React.FC<{ nama: string; f: number; durasi: number; bicara?: Record<string, number>; mulut?: Record<string, string>; kam?: number[]; sisip?: { di: string; node: React.ReactNode } }> = ({ nama, f, durasi, bicara = {}, mulut = {}, kam, sisip }) => {
  const vf = useCurrentFrame();
  const layers = SCENES[nama].layers;
  // Urutan XFL: indeks 0 = paling atas. Render dari bawah ke atas.
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#000" }}>
      {layers
        .map((l, i) => ({ l, i }))
        .reverse()
        .filter(({ l }) => l.tipe !== "mask")
        .map(({ l, i }) => {
          const j = jalan(l, f, elemenPada(l, f));
          const els = hidup(nama, l, vf, j.els, durasi, 2, mulut[l.nama] ?? "", kam);
          const lama = latarLama(l, f);
          const pudar = lama && { ...lama, els: hidup(nama, l, vf, lama.els, durasi, 2, "", kam) };
          return (
            <React.Fragment key={i}>
            {sisip?.di === l.nama && sisip.node /* lapisan tambahan tepat di bawah layer ini */}
            <AbsoluteFill style={l.induk != null ? gayaMask(hidup(nama, layers[l.induk], vf, elemenPada(layers[l.induk], f), durasi, 2, "", kam)) : undefined}>
              <AbsoluteFill style={gerakLayer(els, vf, bicara[l.nama] ?? 0, i * 1.7)}>
                <AbsoluteFill style={j.gaya}>
                  {els.map((el, q) => <Elemen key={q} el={el} />)}
                </AbsoluteFill>
              </AbsoluteFill>
              {pudar && <AbsoluteFill style={{ opacity: pudar.o }}>{pudar.els.map((el, q) => <Elemen key={q} el={el} />)}</AbsoluteFill>}
            </AbsoluteFill>
            </React.Fragment>
          );
        })}
      {/* pastikan SVG mask sudah termuat sebelum frame diambil */}
      {layers.filter((l) => l.tipe === "mask").flatMap((l) => elemenPada(l, f))
        .filter((e): e is Sym => "n" in e)
        .map((e, j) => <Img key={"pre" + j} src={staticFile("aset/" + e.n)} style={{ position: "absolute", width: 1, height: 1, opacity: 0 }} />)}
    </AbsoluteFill>
  );
};
