import { AbsoluteFill, Img, staticFile } from "remotion";

// Komposisi bantu: lembar kontak aset (bukan bagian video). Pilih grup via props.
export const Galeri: React.FC<{ files: string[]; cols: number }> = ({ files, cols }) => (
  <AbsoluteFill style={{ background: "#ccc", flexDirection: "row", flexWrap: "wrap" }}>
    {files.map((f) => (
      <div key={f} style={{ width: 1920 / cols, height: 1080 / Math.ceil(files.length / cols), position: "relative", border: "1px solid #888" }}>
        <Img src={staticFile("aset/" + f)} style={{ width: "100%", height: "88%", objectFit: "contain" }} />
        <div style={{ fontSize: 16, fontFamily: "sans-serif", textAlign: "center" }}>{f}</div>
      </div>
    ))}
  </AbsoluteFill>
);
