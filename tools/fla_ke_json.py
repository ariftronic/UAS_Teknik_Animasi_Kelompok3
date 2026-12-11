"""Baca timeline scene dari One_For_All_Aset.fla (hanya dibaca) -> src/fla_timeline.json.
Jalankan: PYTHONUTF8=1 python tools/fla_ke_json.py [path.fla]

Isi JSON: {scene: {"durasi": n, "layers": [...]}} dengan layer urut ATAS -> BAWAH (urutan XFL).
Layer: {nama, tipe ("mask"/""), induk (indeks layer mask atau null), frames: [{i, d, tw, ease, el: [...]}]}
Elemen simbol: {n: nama library, m: [a,b,c,d,tx,ty], p: [titik transformasi x,y], a: alpha}
Elemen bentuk: {rect: [x,y,w,h], warna}  (hanya persegi; cukup untuk mask judul & layar hitam)
"""
import json, re, struct, sys, zlib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FLA = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "Kelompok 3/UTS Teknik Animasi 2D/Aset_Arif/One_For_All_Aset.fla"
X = "{http://ns.adobe.com/xfl/2008/}"


def baca_entri(nama):
    # FLA ini central directory-nya rusak, jadi baca lewat local file header satu per satu.
    b = FLA.read_bytes()
    i = 0
    while (i := b.find(b"PK\x03\x04", i)) >= 0:
        meth = struct.unpack("<H", b[i + 8:i + 10])[0]
        csz = struct.unpack("<I", b[i + 18:i + 22])[0]
        nl, el = struct.unpack("<HH", b[i + 26:i + 30])
        n = b[i + 30:i + 30 + nl].decode("utf8", "replace")
        s = i + 30 + nl + el
        if n == nama:
            raw = b[s:s + csz] if csz else b[s:]
            return zlib.decompressobj(-15).decompress(raw) if meth == 8 else raw
        i += 4
    raise FileNotFoundError(nama)


def rect_dari_edges(shape):
    angka = []
    for e in shape.iter(X + "Edge"):
        for x, y in re.findall(r"(-?[\d.]+)\s+(-?[\d.]+)", re.sub(r"S\d", "", e.get("edges", ""))):
            angka.append((float(x) / 20, float(y) / 20))  # twips -> px
    xs, ys = [p[0] for p in angka], [p[1] for p in angka]
    sc = shape.find(f".//{X}SolidColor")
    return {"rect": [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)],
            "warna": (sc.get("color") if sc is not None else None) or "#000000"}


def elemen(e):
    tag = e.tag.replace(X, "")
    if tag == "DOMShape":
        return rect_dari_edges(e)
    if tag != "DOMSymbolInstance":
        raise ValueError(f"elemen tak dikenal: {tag}")
    m = e.find(f"{X}matrix/{X}Matrix")
    mm = [float(m.get(k, d)) if m is not None else float(d) for k, d in
          (("a", 1), ("b", 0), ("c", 0), ("d", 1), ("tx", 0), ("ty", 0))]
    p = e.find(f"{X}transformationPoint/{X}Point")
    c = e.find(f"{X}color/{X}Color")
    out = {"n": e.get("libraryItemName"), "m": [round(v, 4) for v in mm],
           "p": [float(p.get("x", 0)), float(p.get("y", 0))] if p is not None else [0, 0]}
    if c is not None and c.get("alphaMultiplier") is not None:
        out["a"] = float(c.get("alphaMultiplier"))
    return out


def main():
    root = ET.fromstring(baca_entri("DOMDocument.xml"))
    hasil = {}
    for tl in root.iter(X + "DOMTimeline"):
        layers = []
        for L in tl.find(X + "layers"):
            frames = []
            for f in L.find(X + "frames"):
                els = f.find(X + "elements")
                frames.append({"i": int(f.get("index")), "d": int(f.get("duration", 1)),
                               "tw": f.get("tweenType"), "ease": int(f.get("acceleration", 0)),
                               "el": [elemen(e) for e in (els if els is not None else [])]})
            pi = L.get("parentLayerIndex")
            layers.append({"nama": L.get("name"), "tipe": L.get("layerType", ""),
                           "induk": int(pi) if pi is not None else None, "frames": frames})
        durasi = max(f["i"] + f["d"] for l in layers for f in l["frames"])
        hasil[tl.get("name")] = {"durasi": durasi, "layers": layers}
        print(tl.get("name"), durasi, len(layers))
    assert sum(s["durasi"] for s in hasil.values()) == 5040, "total frame FLA bukan 5040"
    # ukuran asli tiap SVG (untuk titik kaki karakter & mask)
    ukuran = {}
    for svg in (ROOT / "public" / "aset").glob("*.svg"):
        w, h = re.search(r'<svg[^>]*width="([\d.]+)"[^>]*height="([\d.]+)"', svg.read_text(encoding="utf8")).groups()
        ukuran[svg.name] = [float(w), float(h)]
    (ROOT / "src" / "fla_timeline.json").write_text(
        json.dumps({"scenes": hasil, "ukuran": ukuran}, separators=(",", ":")), encoding="utf8")


if __name__ == "__main__":
    main()
