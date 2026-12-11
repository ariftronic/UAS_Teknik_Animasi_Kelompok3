"""Varian 'mata tertutup' (<pose>_Kedip.svg) dan 'mulut terbuka' (<pose>_Bicara.svg, juga _Kedip_Bicara.svg) untuk tiap pose CHR_: mata diganti garis lengkung di tengah bola mata.
Dipanggil dari revisi_visual.main(); kapan berkedip diatur hidup() di src/fla.tsx (waktu video).
Mata dikenali dari struktur Figma: anak/Ibu/Bu Lia = grup "Group 22" & "Group 31" (bola mata putih "Vector 144"),
Pak Ivan & pendayung = grup "Mata" (dua bola hitam)."""
import xml.etree.ElementTree as ET

from revisi_visual import ASET, SVG, kotak, markup


def kelopak(x0, y0, x1, y1):
    w, yc = x1 - x0, (y0 + y1) / 2
    return (f'<path d="M{x0:.1f} {yc:.1f}Q{(x0 + x1) / 2:.1f} {yc + (y1 - y0) * 0.32:.1f} {x1:.1f} {yc:.1f}" '
            f'stroke="#090707" stroke-width="{max(4, w * 0.09):.1f}" stroke-linecap="round" fill="none"/>')


def buat(nama):
    svg = ET.parse(ASET / nama).getroot()
    induk = {c: p for p in svg.iter() for c in p}
    ganti = 0
    for g in [g for g in svg.iter(SVG + "g") if g.get("id") in ("Group 22", "Group 31")]:
        putih = next((p for p in g.iter(SVG + "path") if (p.get("id") or "").startswith("Vector 144")), None)
        if putih is None:
            continue
        p = induk[g]
        i = list(p).index(g)
        p.remove(g)
        markup(p, kelopak(*kotak(putih)), i)
        ganti += 1
    for g in [g for g in svg.iter(SVG + "g") if g.get("id") == "Mata"]:
        bola = [p for p in g.iter(SVG + "path") if p.get("fill") not in ("white", "#FFFFFF", "#ffffff") and p.get("d")]
        p = induk[g]
        i = list(p).index(g)
        p.remove(g)
        for b in bola:
            markup(p, kelopak(*kotak(b)), i)
            ganti += 1
    if ganti < 2:
        return None
    keluar = nama.replace(".svg", "_Kedip.svg")
    ET.ElementTree(svg).write(ASET / keluar, encoding="utf-8")
    return keluar


def mulut_terbuka(nama, bentuk="A"):
    """Mulut ("Mulut": path/grup; relawan: garis senyum "Vector 142") diganti mulut terbuka: rongga gelap + lidah.
    bentuk vokal A/I/U/E/O -> <pose>_M<bentuk>.svg (A lebar tinggi, I lebar pipih bergigi, U kecil bulat, E sedang bergigi,
    O bulat). Jadwal per frame: tools/mulut_vo.py; dipilih di hidup()."""
    svg = ET.parse(ASET / nama).getroot()
    induk = {c: p for p in svg.iter() for c in p}
    m = next((n for n in svg.iter() if n.get("id") == "Mulut"), None)
    if m is None:  # relawan: garis senyum; cek `is None`, bukan `or` (path tanpa anak bernilai False)
        m = next((n for n in svg.iter() if n.get("id") == "Vector 142" and n.get("stroke") == "#2D0000"), None)
    if m is None:
        return None
    jalur = [n for n in m.iter(SVG + "path") if n.get("d")]
    kotak_ = [kotak(n) for n in jalur]
    x0, y0 = min(k[0] for k in kotak_), min(k[1] for k in kotak_)
    x1, y1 = max(k[2] for k in kotak_), max(k[3] for k in kotak_)
    cx, cy, r0 = (x0 + x1) / 2, (y0 + y1) / 2, max((x1 - x0) * 0.42, 6)
    kx, ky, gigi = {"A": (1, 0.85, 0), "I": (1.1, 0.34, 1), "U": (0.5, 0.5, 0), "E": (0.95, 0.5, 1), "O": (0.66, 0.76, 0)}[bentuk]
    rx, ry = r0 * kx, r0 * ky
    p = induk[m]
    i = list(p).index(m)
    p.remove(m)
    isi = (f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="#5a1414"/>'
           + (f'<rect x="{cx - rx * 0.7:.1f}" y="{cy - ry:.1f}" width="{rx * 1.4:.1f}" height="{ry * 0.55:.1f}" fill="#ffffff"/>' if gigi else
              f'<ellipse cx="{cx:.1f}" cy="{cy + ry * 0.45:.1f}" rx="{rx * 0.6:.1f}" ry="{ry * 0.35:.1f}" fill="#e46f6f"/>'))
    tr = f' transform="{m.get("transform")}"' if m.get("transform") else ""  # geseran dari rapikan_mulut ikut
    markup(p, f'<g{tr}>{isi}</g>', i)
    keluar = nama.replace(".svg", f"_M{bentuk}.svg")
    ET.ElementTree(svg).write(ASET / keluar, encoding="utf-8")
    return keluar


def rapikan_mulut(nama):
    """Pose kostum (_Tas/_Piyama/...) yang mulut aslinya jauh dari tengah mata (K03, K04, K10: kepala dimiringkan di
    Figma tapi mulut tertinggal) -> mulut digeser ke bawah tengah mata. File pose asli tidak diubah."""
    svg = ET.parse(ASET / nama).getroot()
    n = {e.get("id"): e for e in svg.iter() if e.get("id")}
    if "Mulut" not in n or "Group 22" not in n or "Group 31" not in n:
        return
    m = [kotak(p) for p in n["Mulut"].iter(SVG + "path") if p.get("d")]
    mata = [kotak(next(p for p in n[g].iter(SVG + "path") if (p.get("id") or "").startswith("Vector 144"))) for g in ("Group 22", "Group 31")]
    dx = sum((a[0] + a[2]) / 2 for a in mata) / 2 - (min(a[0] for a in m) + max(a[2] for a in m)) / 2
    if abs(dx) > 10:
        n["Mulut"].set("transform", f"translate({dx * 0.9:.1f} 0)")
        ET.ElementTree(svg).write(ASET / nama, encoding="utf-8")


def buat_kedip(data):
    import re
    for nama in [n for n in data["ukuran"] if re.search(r"_(Tas|Piyama|Kasual|Pelampung|Teman)\.svg$", n)]:
        rapikan_mulut(nama)
    for nama in [n for n in data["ukuran"] if n.startswith("CHR_") and not re.search(r"_(Kedip|M[AIUEO])\.svg$", n)]:
        if not (ASET / nama).exists():
            continue
        for v in (buat(nama), nama):  # mulut terbuka juga untuk pose yang sedang berkedip
            for bentuk in "AIUEO":
                if v and (b := mulut_terbuka(v, bentuk)):
                    data["ukuran"][b] = data["ukuran"][nama]
            if v and v != nama:
                data["ukuran"][v] = data["ukuran"][nama]


if __name__ == "__main__":  # uji cepat: satu pose anak & satu Pak Ivan harus punya varian
    assert buat("CHR_Raka_K02_Kagum.svg") and buat("CHR_Ivan_1_Siap.svg")
    assert all(mulut_terbuka(n, b) for n in ("CHR_Raka_K02_Kagum.svg", "CHR_Ivan_1_Siap.svg", "CHR_Pendayung.svg") for b in "AIUEO")
    print("ok")
