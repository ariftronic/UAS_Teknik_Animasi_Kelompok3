import { AbsoluteFill, Img, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

// Kartu Pesan Akhir: naskah & sheet Continuity minta Raka, Dika, dan warga berdiri di tepi sungai.
// FLA belum punya layer ini, jadi dipakai pose yang sudah ada (Raka K02, Dika K10, Bu Lia I01, Pak Ivan 5)
// dan diletakkan di kiri/kanan bawah supaya kartu teks di tengah tetap kosong & terbaca.
export const WARGA = [
  { src: "CHR_Raka_K02_Kagum_Kasual.svg", w: 340, h: 554, x: 125, s: 0.62, tunda: 0 },
  { src: "CHR_Dika_K10_Tepuk_Kasual.svg", w: 314, h: 554, x: 310, s: 0.62, tunda: 4 },
  { src: "CHR_Pendayung.svg", w: 320, h: 680, x: 495, s: 0.6, tunda: 16 }, // relawan S5-S6
  { src: "CHR_Ibu_I01_Siaga.svg", w: 330, h: 596, x: 1615, s: 0.64, tunda: 8 },
  { src: "CHR_Ivan_5_Santai.svg", w: 880, h: 1180, x: 1795, s: 0.4, tunda: 12, balik: true },
];
const KAKI = 1052; // garis rumput di depan sungai

export const KartuWarga: React.FC = () => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill>
      {WARGA.map((c, i) => {
        // muncul dengan pegas (overshoot = squash & stretch kecil), lalu bernapas/melambai pelan
        const p = spring({ frame: f - c.tunda, fps, config: { damping: 9, stiffness: 120, mass: 0.7 } });
        const napas = Math.sin((f / fps) * Math.PI * 1.2 + i);
        const sy = p * (1 + 0.012 * napas), sx = (1 + (1 - p) * 0.25) * (1 - 0.006 * napas); // melebar saat pendek, menyempit saat overshoot
        const w = c.w * c.s, h = c.h * c.s;
        return (
          <Img key={c.src} src={staticFile("aset/" + c.src)} style={{
            position: "absolute", left: c.x - w / 2, top: KAKI - h, width: w, height: h,
            transformOrigin: "50% 100%", opacity: Math.min(1, p * 2),
            transform: `translateY(${(1 - Math.min(p, 1)) * 40}px) scale(${(c.balik ? -1 : 1) * sx}, ${sy})`,
          }} />
        );
      })}
    </AbsoluteFill>
  );
};
