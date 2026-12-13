"""Buat frame siklus jalan (8 frame) untuk pose tokoh yang berpindah tempat di timeline.
Tokoh menghadap depan, jadi kaki diangkat bergantian dan lengan berayun kecil dari bahu
(berlawanan dengan kaki). Goyang badan & naik-turun langkah ditambahkan di src/fla.tsx. Hasil: public/aset/<pose>_J0..J7.svg + src/siklus_jalan.json.
Jalankan setelah tools/revisi_visual.py:  python tools/siklus_jalan.py
"""
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from revisi_visual import ASET, ROOT, SVG, titik_path

N = 12  # frame per siklus (2 langkah); 12 supaya tiap frame video berganti halus


def kotak_grup(g):
    pts = [p for node in g.iter() if node.get("d") for p in titik_path(node.get("d"))]
    xs, ys = [a for a, _ in pts], [b for _, b in pts]
    return min(xs), min(ys), max(xs), max(ys)


def bergerak(data):
    """Pose CHR_ yang ditween berpindah horizontal >= 3 px/frame (jalan, bukan lompat)."""
    hasil = set()
    for scene in data["scenes"].values():
        for layer in scene["layers"]:
            for a, b in zip(layer["frames"], layer["frames"][1:]):
                if not a["tw"] or not a["el"] or not b["el"] or b["i"] != a["i"] + a["d"]:
                    continue
                e0, e1 = a["el"][0], b["el"][0]
                if "n" not in e0 or not e0["n"].startswith("CHR_"):
                    continue
                dx, dy = e1["m"][4] - e0["m"][4], e1["m"][5] - e0["m"][5]
                if abs(dx) >= 3 * a["d"] and abs(dy) < abs(dx) * 0.5:
                    hasil.add(e0["n"])
    return sorted(hasil)


def potong(pts, cx, kiri):
    """Poligon (garis lurus) dipotong setengah bidang x <= cx (kiri) atau x >= cx (Sutherland-Hodgman)."""
    di = (lambda q: q[0] <= cx) if kiri else (lambda q: q[0] >= cx)
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if di(a): out.append(a)
        if di(a) != di(b):
            t = (cx - a[0]) / (b[0] - a[0])
            out.append((cx, a[1] + t * (b[1] - a[1])))
    return out


def rapikan(teks):
    """Pose ekspor Figma lain (Pak Ivan): satu grup "Kaki" (celana satu poligon) dan Lengan_Kiri/Lengan_Kanan.
    Kaki dibelah di selangkangan jadi "Kaki kiri"/"Kaki kanan" supaya bisa diangkat bergantian."""
    if "Kaki kiri" in teks or 'id="Kaki"' not in teks:
        return teks
    ET.register_namespace("", SVG[1:-1])
    svg = ET.fromstring(teks)
    for n in svg.iter():
        if n.get("id") in ("Lengan_Kiri", "Lengan_Kanan"):
            n.set("id", n.get("id").replace("_K", " k"))
    kaki = next(n for n in svg.iter() if n.get("id") == "Kaki")
    x0, _, x1, _ = kotak_grup(kaki)
    cx = (x0 + x1) / 2
    sisi = {True: ET.Element(SVG + "g", {"id": "Kaki kiri"}), False: ET.Element(SVG + "g", {"id": "Kaki kanan"})}
    for c in list(kaki):
        pts = titik_path(c.get("d"))
        a, b = min(q[0] for q in pts), max(q[0] for q in pts)
        if a < cx - 5 and b > cx + 5 and not re.search(r"[CQS]", c.get("d")):  # celana: belah di tengah
            for kiri in (True, False):
                q = potong(pts, cx + (1 if kiri else -1), kiri)  # tumpang 1 px supaya tidak ada celah
                sisi[kiri].append(ET.Element(c.tag, {**c.attrib, "id": c.get("id") + ("_kiri" if kiri else "_kanan"),
                                                       "d": "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in q) + "Z"}))
        else:
            sisi[(a + b) / 2 < cx].append(ET.Element(c.tag, dict(c.attrib)))
        kaki.remove(c)
    kaki.extend([sisi[True], sisi[False]])
    return ET.tostring(svg, encoding="unicode")


def siklus(nama):
    teks = rapikan((ASET / nama).read_text(encoding="utf-8"))
    rok = "Rok " in teks  # gamis/rok panjang: langkah kecil
    angkat, sudut_lengan = (10, 9) if rok else (30, 16)
    keluar = []
    for k in range(N):
        svg = ET.fromstring(teks)
        grup = {g.get("id"): g for g in svg.iter() if g.get("id")}
        fase = math.sin(2 * math.pi * k / N)
        for id_, g in grup.items():
            kiri = " kiri" in id_
            if id_.startswith("Kaki kiri") or id_.startswith("Kaki kanan"):
                # tokoh menghadap depan: kaki diangkat bergantian (bukan diputar ke samping)
                naik = angkat * max(0.0, fase if kiri else -fase)
                _, y0, _, y1 = kotak_grup(g)
                sy = 1 - naik / (y1 - y0)  # dipendekkan dari pinggul: telapak naik, pangkal paha tetap
                g.set("transform", f"translate(0 {y0:.1f}) scale(1 {sy:.3f}) translate(0 {-y0:.1f})")
            elif id_.startswith("Lengan kiri") or id_.startswith("Lengan kanan"):
                x0, y0, x1, y1 = kotak_grup(g)
                th = sudut_lengan * fase * (1 if kiri else -1)
                g.set("transform", f"rotate({th:.2f} {(x0 + x1) / 2:.1f} {y0 + 6:.1f})")
        out = nama.replace(".svg", f"_J{k}.svg")
        ET.ElementTree(svg).write(ASET / out, encoding="utf-8")
        keluar.append(out)
    return keluar


def samping(nama, arah=1):
    """Varian 3/4: arah=1 menghadap kanan (<pose>_S.svg), arah=-1 menghadap kiri (<pose>_SK.svg). Mata, alis, hidung,
    mulut digeser ke arah hadap & dirapatkan, telinga yang jauh tertutup kepala. Teknik putar kepala klasik animasi 2D."""
    svg = ET.parse(ASET / nama).getroot()
    induk = {c: p for p in svg.iter() for c in p}
    node = {n.get("id"): n for n in svg.iter() if n.get("id")}
    wajah = node.get("Wajah asli", node.get("Kepala"))  # Kepala: ekspor Figma Pak Ivan
    if wajah is None:
        return None
    x0, _, x1, _ = kotak_grup(wajah)
    cx, w = (x0 + x1) / 2, x1 - x0
    def bungkus(n, dx, sx=0.86):
        p = induk[n]
        g = ET.Element(SVG + "g", {"transform": f"translate({cx + dx:.1f} 0) scale({sx} 1) translate({-cx:.1f} 0)"})
        p.insert(list(p).index(n), g)
        p.remove(n)
        g.append(n)
    for id_ in ("Group 22", "Group 31", "Mulut", "Vector 147", "Vector 148", "Mata", "Alis", "Kumis", "Pipi"):
        if id_ in node:
            bungkus(node[id_], 0.13 * w * arah)
    for hidung in ("Vector 143", "Hidung"):  # hidung paling dekat ke kamera: bergeser paling jauh
        if hidung in node:
            bungkus(node[hidung], 0.19 * w * arah)
    jauh, dekat = ("Group 26", "Group 28") if arah > 0 else ("Group 28", "Group 26")  # 26 = telinga kanan
    if jauh in node:  # telinga yang jauh tertutup kepala
        induk[node[jauh]].remove(node[jauh])
    if dekat in node:
        bungkus(node[dekat], 0.05 * w * arah, 1)
    out = nama.replace(".svg", "_S.svg" if arah > 0 else "_SK.svg")
    ET.ElementTree(svg).write(ASET / out, encoding="utf-8")
    return out


def main():
    data = json.loads((ROOT / "src/fla_revisi.json").read_text(encoding="utf-8"))
    for lama in (p for p in ASET.glob("*_J*.svg") if re.search(r"_J\d+(_S)?\.svg$", p.name)):
        lama.unlink()
    peta = {}
    for nama in bergerak(data):
        teks = (ASET / nama).read_text(encoding="utf-8")
        if "Kaki kiri" not in rapikan(teks):
            continue
        frames = siklus(nama)
        for f in frames:
            data["ukuran"][f] = data["ukuran"][nama]
            if sm := samping(f):
                data["ukuran"][sm] = data["ukuran"][nama]
        peta[nama] = frames
        print(nama, len(frames))
    assert peta, "tidak ada pose berjalan"
    (ROOT / "src/siklus_jalan.json").write_text(json.dumps(peta, indent=1), encoding="utf-8")
    (ROOT / "src/fla_revisi.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
