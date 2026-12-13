import { AbsoluteFill, Audio, interpolate, Sequence, Series, staticFile, useCurrentFrame } from "remotion";
import { KartuWarga } from "./KartuWarga";
import { elemenPada, FlaScene, SCENES, titik, UKURAN } from "./fla";
import { keFla, Rencana, RENCANA, SceneCfg, TEKS, TOKOH } from "./cues";
import AMPLITUDO from "../tools/amplitudo_vo.json"; // dari tools/amplitudo_vo.py
import MULUT from "../tools/mulut_vo.json"; // vokal per frame, dari tools/mulut_vo.py

const klem = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// Layer FLA yang "berbicara" untuk tiap tokoh.
const LAYER: Record<string, string[]> = {
  Raka: ["Raka"], Dika: ["Dika"], "Pak Ivan": ["Pak_Ivan"], "Bu Lia": ["Bu_Lia"], Ibu: ["Ibu"], "Anak-anak": ["Raka", "Dika"], Relawan: ["Pendayung"],
};

const Subtitle: React.FC<{ id: string; len: number }> = ({ id, len }) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 4, len - 4, len], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 46, opacity: o }}>
      <div style={{ background: "rgba(20,30,40,0.72)", color: "#fff", fontFamily: "Segoe UI, Arial, sans-serif", fontSize: 40,
        padding: "12px 30px", borderRadius: 16, maxWidth: 1500, textAlign: "center", lineHeight: 1.3 }}>
        <b style={{ color: "#ffd166" }}>{TOKOH[id]}:</b> {TEKS[id]}
      </div>
    </AbsoluteFill>
  );
};

// Transisi iris ala kartun di perpindahan lokasi yang belum punya transisi di FLA
// (Opening->S1 sudah mask gelas, S6->S7 dissolve, Kartu punya fade sendiri).
const IRIS = 14;
const IRIS_KELUAR = new Set(["Scene_1", "Scene_3", "Scene_4"]);
const IRIS_MASUK = new Set(["Scene_2", "Scene_4", "Scene_5"]);
export const iris = (nama: string, f: number, durasi: number): string | undefined => {
  const buka = IRIS_MASUK.has(nama) ? interpolate(f, [0, IRIS], [0, 1], klem) : 1;
  const tutup = IRIS_KELUAR.has(nama) ? interpolate(f, [durasi - IRIS, durasi - 1], [1, 0], klem) : 1;
  const t = Math.min(buka, tutup);
  if (t >= 1) return undefined;
  return `circle(${(t * t * (3 - 2 * t) * 1110).toFixed(1)}px at 50% 52%)`;
};

// seberapa kuat tiap layer "bicara" di frame f (keras-pelan suara, ease masuk/keluar); dipakai juga siapkan_animate.cjs
export const bicaraPada = (r: Rencana, f: number): Record<string, number> => {
  const bicara: Record<string, number> = {};
  for (const b of r.baris) {
    const k = interpolate(f, [b.mulai, b.mulai + 3, b.mulai + b.len - 6, b.mulai + b.len - 2], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
    const a = k * ((AMPLITUDO as Record<string, number[]>)[b.id]?.[f - b.mulai] ?? 0); // keras-pelan suara di frame ini
    if (a > 0) for (const l of LAYER[TOKOH[b.id]]) bicara[l] = Math.max(bicara[l] ?? 0, a);
  }
  return bicara;
};

// Kamera fokus ke tokoh yang bicara: mendekat (sampai 1.16x) ke badan atas pembicara selama barisnya, lalu kembali lebar.
// Hasil [skala, geserX, geserY]; geser dibatasi supaya bingkai tetap tertutup gambar. Dipakai juga siapkan_animate.cjs.
export const kameraPada = (nama: string, r: Rencana, f: number): number[] => {
  let w = 0, x = 960, y = 540;
  for (const b of r.baris) {
    if (["s1_01", "s1_05", "s5_04", "s6_02", "s6_03"].includes(b.id)) continue;
    const u = interpolate(f, [b.mulai - 8, b.mulai + 4, b.mulai + b.len - 2, b.mulai + b.len + 10], [0, 1, 1, 0], klem);
    if (u <= w) continue;
    const tengah = keFla(r, b.mulai + b.len / 2), pos: number[][] = [];
    for (const l of SCENES[nama].layers.filter((l) => LAYER[TOKOH[b.id]].includes(l.nama)))
      for (const e of elemenPada(l, tengah)) if ("n" in e && e.n.startsWith("CHR_")) {
        const [ew, eh] = UKURAN[e.n] ?? [300, 550];
        pos.push(titik(e.m, [ew / 2, eh * 0.3]));
      }
    if (!pos.length) continue;
    w = u; x = pos.reduce((a, p) => a + p[0], 0) / pos.length; y = pos.reduce((a, p) => a + p[1], 0) / pos.length;
  }
  const e = w * w * (3 - 2 * w), s = 1 + 0.16 * e;
  const batas = (v: number, lo: number) => Math.min(0, Math.max(lo, v));
  // Exaggeration + timing "KAN UDAH KUBILANG!": punch-in 1.35x dalam 3 frame ke badan atas Dika, tahan, kembali
  // dalam 10 frame; guncangan meredam 10 frame. Elemen ke-4 = alpha garis kejut (layer Garis_Kejut di hidup()).
  const k = nama === "Scene_6" ? r.baris.find((b) => b.id === "s6_03") : undefined;
  const p = k ? interpolate(f, [k.mulai, k.mulai + 3, k.mulai + k.len, k.mulai + k.len + 10], [0, 1, 1, 0], klem) : 0;
  if (k && p > 0) {
    const dika = SCENES[nama].layers.find((l) => l.nama === "Dika")!;
    const el = elemenPada(dika, keFla(r, k.mulai + 2)).find((e) => "n" in e && e.n.startsWith("CHR_"));
    if (el && "n" in el) {
      const [ew, eh] = UKURAN[el.n] ?? [300, 550], [dx, dy] = titik(el.m, [ew / 2, eh * 0.3]);
      const pe = p * p * (3 - 2 * p), s2 = 1 + 0.35 * pe, redam = Math.min(1, Math.max(0, 1 - (f - k.mulai) / 10));
      return [s2, batas(960 - s2 * dx + 10 * Math.sin(f * 2.7) * redam, 1920 * (1 - s2)),
        batas(430 - s2 * dy + 7 * Math.cos(f * 3.3) * redam, 1080 * (1 - s2)), pe];
    }
  }
  return [s, batas(960 - s * x, 1920 * (1 - s)) * e, batas(430 - s * y, 1080 * (1 - s)) * e, 0];
};

// bentuk mulut (vokal A/I/U/E/O, "" = tertutup) tiap layer yang sedang bicara di frame f; dipakai juga siapkan_animate.cjs
export const mulutPada = (r: Rencana, f: number): Record<string, string> => {
  const out: Record<string, string> = {};
  for (const b of r.baris) {
    const v = ((MULUT as Record<string, string>)[b.id] ?? "")[f - b.mulai];
    if (v && v !== "-") for (const l of LAYER[TOKOH[b.id]]) out[l] = v;
  }
  return out;
};

// iris bertepi lembut (feather 60 px), bukan lingkaran tajam: masking tidak kaku
const tepiLembut = (c?: string): React.CSSProperties | undefined => {
  if (!c) return undefined;
  const R = parseFloat(c.slice(7)), g = `radial-gradient(circle at 50% 52%, #000 ${Math.max(0, R - 50)}px, transparent ${R + 10}px)`;
  return { maskImage: g, WebkitMaskImage: g };
};

const Adegan: React.FC<{ cfg: SceneCfg; r: Rencana }> = ({ cfg, r }) => {
  const f = useCurrentFrame();
  const bicara = bicaraPada(r, f);
  const akhirBaris = (id: string) => { const b = r.baris.find((x) => x.id === id)!; return b.mulai + b.len; };
  // ducking: suasana (loop) & musik turun ~7 dB selama ada yang bicara, supaya dialog tidak tenggelam (hujan S4/S5)
  const redam = (t: number) => r.baris.reduce((v, b) => Math.min(v, interpolate(t, [b.mulai - 6, b.mulai, b.mulai + b.len, b.mulai + b.len + 10], [1, 0.45, 0.45, 1], klem)), 1);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={tepiLembut(iris(cfg.nama, f, r.durasi))}>
        <FlaScene nama={cfg.nama} f={keFla(r, f)} durasi={r.durasi} bicara={bicara} mulut={mulutPada(r, f - (f % 2))} kam={kameraPada(cfg.nama, r, f - (f % 2))}
          sisip={cfg.nama === "Kartu_Akhir" ? { di: "Pesan", node: <KartuWarga /> } : undefined} />
      </AbsoluteFill>
      {cfg.nama === "Kartu_Akhir" && ( // wajib oleh lisensi CC BY; daftar lengkap di KREDIT_AUDIO.txt
        <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 14, opacity: interpolate(f, [20, 36], [0, 1], klem) }}>
          <div style={{ color: "rgba(255,255,255,0.92)", textShadow: "0 1px 3px rgba(0,0,0,0.8)", fontFamily: "Segoe UI, Arial, sans-serif", fontSize: 18, textAlign: "center", lineHeight: 1.3, maxWidth: 1060 }}>
            Musik: "Cartoon Suspense" – tyops (CC BY 4.0) · "Scheming Weasel" – Kevin MacLeod (CC BY 3.0)<br />"Gentle beautiful piano" – kjartan_abel (CC BY 4.0) · 
            Musik & SFX lain: Openverse/Freesound (CC0) · Suara tokoh: ElevenLabs (elevenlabs.io) · lengkap di KREDIT_AUDIO.txt
          </div>
        </AbsoluteFill>
      )}
      {r.baris.map((b) => (
        <Sequence key={b.id} from={b.mulai} durationInFrames={b.len} name={b.id}>
          <Audio src={staticFile(`vo/${b.id}.mp3`)} />
          {b.id === "s7_05" && <Audio src={staticFile("vo/s7_05b.mp3")} volume={0.8} />}
          <Subtitle id={b.id} len={b.len} />
        </Sequence>
      ))}
      {cfg.sfx.map((s, i) => {
        const from = s.setelah ? akhirBaris(s.setelah) + 2 : r.keVideo(s.f ?? 0);
        const len = s.loop ? r.durasi : s.len;
        return (
          <Sequence key={i} from={from} durationInFrames={len} name={s.src}>
            <Audio src={staticFile(`sfx/${s.src.endsWith(".wav") ? s.src : s.src + ".mp3"}`)} loop={s.loop} trimBefore={s.trim}
              volume={(t) => s.vol * (s.loop ? interpolate(t, [0, 12, r.durasi - 12, r.durasi], [0, 1, 1, 0], { extrapolateRight: "clamp" }) * redam(from + t) : 1)} />
          </Sequence>
        );
      })}
      {cfg.musik.map((m, i) => {
        const from = m.dari !== undefined ? r.keVideo(m.dari) : 0;
        const to = m.sampai !== undefined ? r.keVideo(m.sampai) : r.durasi;
        const len = to - from;
        const diam = (m.diam ?? []).map((d) => (d.setelah ? akhirBaris(d.setelah) : r.keVideo(d.f ?? 0)) - from).map((a, j) => [a, a + m.diam![j].len]);
        const vol = (t: number) => m.vol
          * interpolate(t, [0, 12, len - 12, len], [0, 1, 1, 0], klem)
          * diam.reduce((v, [a, b]) => v * interpolate(t, [a - 4, a, b, b + 8], [1, 0, 0, 1], klem), 1) * redam(from + t);
        return (
          <Sequence key={"m" + i} from={from} durationInFrames={len} name={m.src}>
            <Audio src={staticFile(`musik/${m.src}.wav`)} loop volume={vol} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

export const OneForAll: React.FC = () => (
  <AbsoluteFill style={{ background: "#000" }}>
    <Series>
      {RENCANA.map(({ cfg, r }) => (
        <Series.Sequence key={cfg.nama} durationInFrames={r.durasi} name={cfg.nama}>
          <Adegan cfg={cfg} r={r} />
        </Series.Sequence>
      ))}
    </Series>
  </AbsoluteFill>
);
