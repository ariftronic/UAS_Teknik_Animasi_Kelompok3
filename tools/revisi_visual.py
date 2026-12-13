"""Buat varian kostum dari pose SVG lokal. Jalankan dengan python."""
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASET = ROOT / "public/aset"
SVG = "{http://www.w3.org/2000/svg}"
ET.register_namespace("", SVG[1:-1])
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def markup(parent, source, index=None):
    item = ET.fromstring(source)
    for node in item.iter():
        node.tag = SVG + node.tag
    if index is None:
        parent.append(item)
    else:
        parent.insert(index, item)


def save(svg, name):
    ET.ElementTree(svg).write(ASET / name, encoding="utf-8")


def titik_path(d):
    """Titik absolut path Figma (perintah huruf besar M L H V C Q S Z) -> [(x, y)]."""
    pts, cur = [], [0.0, 0.0]
    for cmd, args in re.findall(r"([MLHVCQSZ])([^MLHVCQSZ]*)", d):
        v = [float(n) for n in re.findall(r"-?\d*\.?\d+(?:e-?\d+)?", args)]
        if cmd == "H":
            for n in v: cur = [n, cur[1]]; pts.append(tuple(cur))
        elif cmd == "V":
            for n in v: cur = [cur[0], n]; pts.append(tuple(cur))
        else:
            for i in range(0, len(v) - 1, 2):
                pts.append((v[i], v[i + 1]))
            if len(v) >= 2: cur = [v[-2], v[-1]]
    return pts


def kotak(node):
    p = titik_path(node.get("d"))
    xs, ys = [a for a, _ in p], [b for _, b in p]
    return min(xs), min(ys), max(xs), max(ys)


# Palet & motif dari board Figma "Kostum Tambahan" (piyama biru muda bermotif beruang, sandal putih;
# pelampung bebek kuning + atasan oranye; kasual = "tokoh anak 3" kemeja kerah biru muda, celana merah).
DEFS = ('<defs><pattern id="piyama" width="26" height="26" patternUnits="userSpaceOnUse">'
        '<rect width="26" height="26" fill="#A9C8EC"/><circle cx="13" cy="14" r="4" fill="#EAF3FD"/>'
        '<circle cx="9.5" cy="10" r="1.8" fill="#EAF3FD"/><circle cx="16.5" cy="10" r="1.8" fill="#EAF3FD"/></pattern>'
        '<linearGradient id="biruMuda" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#B4D0EE"/><stop offset="1" stop-color="#7FA3CC"/></linearGradient>'
        '<linearGradient id="tosca" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6DB5A8"/><stop offset="1" stop-color="#4A8A7F"/></linearGradient>'
        '<linearGradient id="oranye" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FBB04A"/><stop offset="1" stop-color="#E8892B"/></linearGradient></defs>')
BAJU = ("Kemeja putih", "Vector 151", "Vector 152", "Vector 154", "Vector 155", "Vector 157")
LABEL = {"Dasi merah", "Vector 158", "Rectangle 1", "Rectangle 2", "Rectangle 3"}  # dasi, badge, papan nama


def variant(name, costume, warna=None, akhiran=None):
    output = name.replace(".svg", f"_{akhiran or costume}.svg")
    svg = ET.parse(ASET / name).getroot()
    parts = {node.get("id"): (parent, node) for parent in svg.iter() for node in parent if node.get("id")}
    parent, shirt = parts["Kemeja putih"]
    if costume == "Tas":  # ransel navy seperti Figma
        x, y = map(float, re.match(r"M([\d.]+) ([\d.]+)", shirt.get("d")).groups())
        markup(parent, f'<g transform="translate({x} {y})" stroke="#1E3048" stroke-width="3"><path d="M8 5Q-33 1-38 33L-42 94Q-39 119 9 117L20 34Z" fill="#2F4A6E"/><path d="M-36 65Q-18 55 5 63L2 99Q-14 109-34 98Z" fill="#40618C"/></g>', list(parent).index(shirt))
        markup(parent, f'<path d="M{x+7} {y+3}q-7 35 1 76" stroke="#24395A" stroke-width="8" fill="none"/>', list(parent).index(shirt) + 1)
        save(svg, output)
        return output
    markup(svg, DEFS, 0)
    for id_ in LABEL:
        if id_ in parts:
            parts[id_][0].remove(parts[id_][1])
    atas = {"Piyama": "url(#piyama)", "Pelampung": "url(#oranye)", "Kasual": warna or ("url(#tosca)" if "_Dika_" in name else "url(#biruMuda)")}[costume]
    for id_ in BAJU:
        if id_ in parts:
            parts[id_][1].set("fill", atas)
    if costume == "Piyama":
        for id_, (_, part) in parts.items():
            if re.match(r"(Celana merah|Vector 16[2356])(_\d)?$", id_):  # celana, kaki, kaus kaki -> celana panjang
                part.set("fill", "url(#piyama)")
            elif re.match(r"Vector 161(_\d)?$", id_):
                part.set("fill", "#7FA3CC")  # karet pinggang
            elif re.match(r"Vector 167(_\d)?$", id_):
                part.set("fill", "#F6F1EA")  # sandal putih
            elif re.match(r"Vector 169(_\d)?$", id_):
                part.set("fill", "#E6DED3")
            elif re.match(r"Vector 172(_\d)?$", id_):
                part.set("fill", "#CFC5B8")
        # lengan panjang: tumpuk salinan lengan bawah berwarna piyama, dipotong lingkaran dari bahu sebelum telapak (0.62: telapak tetap warna kulit saat lengan diangkat)
        for lengan, kulit in (("Vector 155", "Vector 160"), ("Vector 154", "Vector 159")):
            if lengan not in parts or kulit not in parts:
                continue
            g, k = parts[kulit]
            x0, y0, x1, y1 = kotak(parts[lengan][1])
            bx, by = (x0 + x1) / 2, y0  # pangkal bahu
            jauh = max(math.hypot(px - bx, py - by) for px, py in titik_path(k.get("d")))
            cid = "potong" + lengan.split()[1]
            markup(svg, f'<defs><clipPath id="{cid}"><circle cx="{bx:.1f}" cy="{by:.1f}" r="{jauh * 0.62:.1f}"/></clipPath></defs>', 0)
            markup(g, f'<path d="{k.get("d")}" fill="url(#piyama)" clip-path="url(#{cid})"/>', list(g).index(k) + 1)
    if costume == "Pelampung":  # ban pelampung bebek di pinggang, di bawah lengan
        x0, _, x1, _ = kotak(shirt)
        _, sy0, _, sy1 = kotak(parts["Vector 161"][1]) if "Vector 161" in parts else kotak(parts["Celana merah"][1])
        cx, cy, rx = (x0 + x1) / 2, (sy0 + sy1) / 2 - 4, (x1 - x0) * 0.66
        ry = rx * 0.3
        posisi = max(list(parent).index(parts[i][1]) for i in BAJU if i in parts and parts[i][0] is parent) + 1
        markup(parent, f'<g stroke-linejoin="round"><ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="#FFD43B" stroke="#DDA215" stroke-width="4"/>'
                       f'<path d="M{cx - rx * 0.8:.1f} {cy - ry * 0.35:.1f}Q{cx:.1f} {cy - ry * 0.9:.1f} {cx + rx * 0.8:.1f} {cy - ry * 0.35:.1f}" stroke="#FFF1A8" stroke-width="5" fill="none" stroke-linecap="round"/>'
                       f'<circle cx="{cx:.1f}" cy="{cy - ry * 0.9:.1f}" r="{ry * 0.95:.1f}" fill="#FFD43B" stroke="#DDA215" stroke-width="4"/>'
                       f'<ellipse cx="{cx + ry * 0.55:.1f}" cy="{cy - ry * 0.75:.1f}" rx="{ry * 0.55:.1f}" ry="{ry * 0.28:.1f}" fill="#F28C28"/>'
                       f'<circle cx="{cx - ry * 0.15:.1f}" cy="{cy - ry * 1.15:.1f}" r="{ry * 0.16:.1f}" fill="#1A1717"/></g>', posisi)
    save(svg, output)
    return output


def buat_pendayung():
    """Tokoh 'laki dewasa' dari Figma + dayung yang digenggam tangan kanan (tangan menutup gagang)."""
    src = ET.parse(ROOT / "tools/figma_laki_dewasa.svg").getroot()
    s, ox, oy = 0.09195, 40, 330  # potong ke tubuh tokoh (viewBox Figma 3876x7001), lebar jadi 320 px
    svg = ET.fromstring(f'<svg xmlns="{SVG[1:-1]}" width="320" height="680" viewBox="0 0 320 680"/>')
    hx, hy = 262, 405  # telapak kanan setelah dipotong & diskalakan
    dx = 0.18  # kemiringan gagang
    markup(svg, f'<g stroke-linecap="round"><path d="M{hx - 175 * dx:.1f} {hy - 175}L{hx + 245 * dx:.1f} {hy + 245}" stroke="#8B5A2B" stroke-width="11"/>'
                f'<path d="M{hx - 175 * dx - 13:.1f} {hy - 175}h26" stroke="#6E4520" stroke-width="10"/>'
                f'<ellipse cx="{hx + 250 * dx:.1f}" cy="{hy + 238}" rx="20" ry="52" fill="#A8703A" stroke="#6E4520" stroke-width="4" transform="rotate({-math.degrees(math.atan(dx)):.1f} {hx + 250 * dx:.1f} {hy + 238})"/></g>')
    g = ET.SubElement(svg, SVG + "g", {"transform": f"scale({s}) translate({-ox} {-oy})"})
    for child in list(src):
        g.append(child)
    markup(svg, f'<rect x="{hx - 15}" y="{hy - 9}" width="30" height="18" rx="9" fill="#FFDBC3" stroke="#E3B99E" stroke-width="2"/>')
    save(svg, "CHR_Pendayung.svg")
    return "CHR_Pendayung.svg", [320, 680]


# Kamar S4 (koordinat BG_Kamar_Malam): pintu x60-360 y300-812, bantal ~(555,690), kasur x440-1100.
PINTU = (60, 300)
TIDUR_SAMPAI = 440  # frame FLA Raka melompat bangun (pose Terkejut)
PINTU_BUKA = (176, 16)  # mulai, lama (frame FLA); Ibu muncul di ambang pada 186-192


def adegan_kamar(data):
    """Raka berbaring tidur berselimut sampai terkejut; pintu membuka ke lorong terang sebelum Ibu masuk."""
    tulis = lambda nama, isi: (ASET / nama).write_text(isi, encoding="utf-8")
    tulis("PROP_Daun_Pintu.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="512" viewBox="0 0 300 512">'
          '<rect width="300" height="512" fill="#6b4b2e"/><rect x="25" y="25" width="250" height="210" fill="#5a3e26"/>'
          '<rect x="25" y="260" width="250" height="220" fill="#5a3e26"/><circle cx="260" cy="260" r="12" fill="#e9c46a"/></svg>')
    tulis("OVL_Lorong_Pintu.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="512" viewBox="0 0 300 512">'
          '<defs><linearGradient id="lampu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFE6B0"/>'
          '<stop offset="1" stop-color="#C98E4E"/></linearGradient></defs>'
          '<rect width="300" height="512" fill="#3a2a1c"/><rect x="12" y="12" width="276" height="500" fill="url(#lampu)"/>'
          '<rect x="12" y="380" width="276" height="132" fill="#8a6a48" opacity="0.55"/></svg>')
    # selimut seukuran isinya (Animate memangkas ruang kosong SVG saat impor), ditempatkan di SELIMUT
    tulis("PROP_Selimut.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="522" height="196" viewBox="584 596 522 196">'
          '<path d="M600 714Q604 622 690 596H1072Q1106 600 1106 660V792H598Q584 752 600 714Z" fill="#4f7cac"/>'
          '<path d="M630 640Q648 614 692 610H1068" stroke="#7fa3cc" stroke-width="12" stroke-linecap="round" fill="none"/>'
          '<path d="M720 690Q760 676 800 692M880 700Q930 684 980 702" stroke="#3f6894" stroke-width="5" stroke-linecap="round" fill="none"/></svg>')
    data["ukuran"].update({"PROP_Daun_Pintu.svg": [300, 512], "OVL_Lorong_Pintu.svg": [300, 512], "PROP_Selimut.svg": [522, 196]})

    scene = data["scenes"]["Scene_4"]
    layers = scene["layers"]
    akhir = scene["durasi"]
    raka = next(l for l in layers if l["nama"] == "Raka")
    s = 0.62  # berbaring: sumbu tinggi pose -> sumbu X layar, kepala di kiri (bantal)
    for k in raka["frames"]:
        if k["i"] >= TIDUR_SAMPAI:
            continue
        for el in k["el"]:
            napas = el["m"][3] / el["m"][0]  # squash 0.70->0.67 asli jadi tarikan napas
            el["m"] = [0, -s, s * napas, 0, 479, 785]
    def kunci(i, d, el, tw=None, ease=0):
        return {"i": i, "d": d, "tw": tw, "ease": ease, "el": el}
    selimut = [kunci(0, TIDUR_SAMPAI, [{"n": "PROP_Selimut.svg", "m": [1, 0, 0, 1, 584, 596], "p": [0, 0]}]),
               kunci(TIDUR_SAMPAI, akhir - TIDUR_SAMPAI, [])]
    layers.insert(layers.index(raka), {"nama": "Selimut", "tipe": "", "induk": None, "frames": selimut})

    mulai, lama = PINTU_BUKA
    daun = lambda sx: [{"n": "PROP_Daun_Pintu.svg", "m": [sx, 0, 0, 1, *PINTU], "p": [0, 0]}]
    pintu = [kunci(0, mulai, daun(1)), kunci(mulai, lama, daun(1), tw="motion", ease=100),
             kunci(mulai + lama, akhir - mulai - lama, daun(0.16))]  # membuka ke dalam, berengsel di kiri
    lorong = [kunci(0, mulai, []), kunci(mulai, akhir - mulai, [{"n": "OVL_Lorong_Pintu.svg", "m": [1, 0, 0, 1, *PINTU], "p": [0, 0]}])]
    bg = next(i for i, l in enumerate(layers) if l["nama"] == "BG")
    layers[bg:bg] = [{"nama": "Daun_Pintu", "tipe": "", "induk": None, "frames": pintu},
                     {"nama": "Lorong", "tipe": "", "induk": None, "frames": lorong}]

    ibu = next(l for l in layers if l["nama"] == "Ibu")
    for k in ibu["frames"]:  # aslinya sepatu di atas permukaan banjir (terlihat melayang): kaki masuk ke air
        for el in k["el"]:
            el["m"][5] += 45
    masuk = next(k for k in ibu["frames"] if k["el"])  # keyframe pertama Ibu (192): muncul pelan dari lorong
    awal = masuk["i"] - 6
    ibu["frames"][0]["d"] = awal
    ibu["frames"].insert(1, kunci(awal, 6, [dict(masuk["el"][0], a=0)], tw="motion"))


def ombak(lebar, tinggi, isi, garis):
    """Air seukuran isinya: puncak ombak tepat di y=0 (Animate memangkas ruang kosong), permukaan rata-rata di y=6."""
    d = "M0,6 " + " ".join(f"Q{x + 40},{-6 if (x // 80) % 2 == 0 else 18} {x + 80},6" for x in range(0, lebar, 80))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{lebar}" height="{tinggi}" viewBox="0 0 {lebar} {tinggi}">'
            f'<path d="{d} V{tinggi} H0Z" {isi}/>{garis}</svg>')


def air_alami(data):
    """Benda & tokoh terendam sebagian: air kamar menutup lantai (kaki Ibu, kaki kasur, sandal setengah tenggelam);
    di luar, air depan setengah transparan menutup lambung perahu & bagian bawah sampah yang mengapung."""
    tulis = lambda nama, isi: (ASET / nama).write_text(isi, encoding="utf-8")
    buih = '<path d="M20,21 ' + " ".join(f"Q{x + 27},{13 if (x // 55) % 2 == 0 else 29} {x + 55},21" for x in range(20, 1880, 55)) + \
           '" stroke="#c8ad8c" stroke-width="6" fill="none"/>'
    tulis("OVL_Air_Kamar.svg", ombak(1920, 420, 'fill="#8d6e4f" opacity="0.86"', buih +
          ''.join(f'<ellipse cx="{x}" cy="{y}" rx="40" ry="6" fill="#c8ad8c" opacity="0.6"/>' for x, y in ((300, 90), (900, 140), (1500, 80)))))
    riak = "".join(f'<path d="M{x},{y - DEPAN} q30,-10 60,0 t60,0" stroke="#c8ad8c" stroke-width="5" fill="none"/>'
                   for x, y in ((1100, 800), (1400, 880), (1700, 820), (1250, 980), (1600, 1030)))  # riak BG tetap terlihat
    # lebih lebar satu periode ombak (160 px): digeser pelan oleh hidup() di fla.tsx tanpa tepi terlihat
    tulis("OVL_Air_Depan.svg", ombak(1920 + 160, 1080 - DEPAN, 'fill="#8d6e4f" opacity="0.72"',
          riak))
    data["ukuran"].update({"OVL_Air_Kamar.svg": [1920, 420], "OVL_Air_Depan.svg": [1920 + 160, 1080 - DEPAN]})

    layers = data["scenes"]["Scene_4"]["layers"]
    air = next(l for l in layers if l["nama"] == "Air")
    naik = {}
    for k in air["frames"]:
        for el in k["el"]:
            lama = 960 * el["m"][3] + el["m"][5]  # permukaan OVL_Air_Banjir asli (ombak di y=960, diskala dari atas)
            baru = 830 - 0.3 * (960 - lama)  # mulai sedikit di atas lantai (kaki kasur ~828), naik ke ~770 (kasur tetap kering)
            naik[k["i"]] = baru - lama
            el.update(n="OVL_Air_Kamar.svg", m=[1, 0, 0, 1, 0, baru - 6])
    sandal = next(l for l in layers if l["nama"] == "Sandal")
    for k in sandal["frames"]:
        geser = naik[max(i for i in naik if i <= k["i"])]
        for el in k["el"]:
            el["m"][5] += geser + 40  # titik tengah sandal tepat di permukaan, ayunan asli tetap
    layers.remove(sandal)
    layers.insert(layers.index(air) + 1, sandal)  # di bawah air: separuh bawah tertutup air keruh

    for nama in ("Scene_5", "Scene_6"):
        scene = data["scenes"][nama]
        for l in scene["layers"]:
            if l["nama"] in ("Gelas", "Sedotan", "Kertas", "Bungkus"):
                for k in l["frames"]:
                    for el in k["el"]:
                        el["m"][5] += 25  # sepertiga bawah sampah di bawah garis air depan
        atas = 1 if scene["layers"][0]["nama"] == "Dissolve" else 0  # tetap di bawah transisi ke taman
        scene["layers"].insert(atas, {"nama": "Air_Depan", "tipe": "", "induk": None,
                                      "frames": [{"i": 0, "d": scene["durasi"], "tw": None, "ease": 0,
                                                  "el": [{"n": "OVL_Air_Depan.svg", "m": [1, 0, 0, 1, 0, DEPAN], "p": [0, 0]}]}]})


DEPAN = 734  # puncak ombak air depan; permukaan rata-rata 740 (garis air lambung perahu)
HUJAN = 240  # periode tegak pola hujan (px); hidup() menggesernya modulo ini


def kunci(i, d, el, tw=None, ease=0):
    return {"i": i, "d": d, "tw": tw, "ease": ease, "el": el}


# Sampah plastik kecil (rapat dari x=0, y=0): botol, kantong, gelas plastik, kaleng, styrofoam, botol.
SAMPAH = ('<rect x="0" y="14" width="96" height="34" rx="14" fill="#bfe3f2" stroke="#6fa8c4" stroke-width="3"/>'
          '<rect x="96" y="22" width="18" height="18" rx="4" fill="#d9534f"/><path d="M20 22h50" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity="0.7"/>'
          '<path d="M300 40Q310 4 350 10Q380 0 408 18Q440 30 416 50Q360 60 310 54Z" fill="#f2f2f2" stroke="#b9b9b9" stroke-width="3"/>'
          '<path d="M600 12h56l-8 42h-40Z" fill="#f7f7f7" stroke="#c4c4c4" stroke-width="3"/><path d="M604 22h48" stroke="#e76f51" stroke-width="6"/>'
          '<rect x="850" y="16" width="70" height="34" rx="6" fill="#c9ccd1" stroke="#8d939b" stroke-width="3"/><rect x="866" y="20" width="36" height="26" fill="#2a9d8f"/>'
          '<path d="M1100 20l90-8 14 30-92 10Z" fill="#fbfbf5" stroke="#cfcfc2" stroke-width="3"/>'
          '<rect x="1300" y="18" width="80" height="28" rx="12" fill="#cfe8c9" stroke="#7fae76" stroke-width="3"/><rect x="1380" y="25" width="16" height="14" rx="3" fill="#3d7dd8"/>')


def latar_depan(nama):
    """<BG>_Depan.svg: bagian latar taman yang ada di depan sungai (mulai rumput y=770: pohon, semak, bangku, rumput),
    tanpa lapisan warna penuh di akhir (tint sore/gelap sudah ada di latar belakang). Kanvas penuh menjaga titik asal."""
    teks = (ASET / nama).read_text(encoding="utf-8")
    kepala = teks[:teks.index(">") + 1]
    defs = teks[teks.index("<defs>"):teks.index("</defs>") + 7] if "<defs>" in teks else ""
    isi = teks[teks.index('<path d="M0,770'):teks.rindex("</svg>")]
    isi = re.sub(r'<rect width="1920" height="1080"[^>]*/>\s*$', "", isi.rstrip())
    # pohon depan 1.7x (aslinya hampir setinggi anak): pangkal batang (y lokal 160) tetap menapak di tanah
    def besar(m, k=1.7):
        x, y, sk = float(m.group(1)), float(m.group(2)), float(m.group(3))
        return f'<g transform="translate({x:g},{y + 160 * sk * (1 - k):.1f}) scale({sk * k:.3f})"><rect x="-22" y="-40" width="44" height="200"'
    isi = re.sub(r'<g transform="translate\(([\d.]+),([\d.]+)\) scale\(([\d.]+)\)"><rect x="-22" y="-40" width="44" height="200"', besar, isi)
    (ASET / nama.replace(".svg", "_Depan.svg")).write_text(
        kepala + '<rect id="Kanvas" width="1920" height="1080" fill="#ffffff" opacity="0.004"/>' + defs + isi + "</svg>", encoding="utf-8")


def suasana_luar(data):
    """Sungai mengalir + sampah & air keruh di sungai (hilang saat bebersih S7), burung, dan daun tertiup angin.
    Hanya saat latar = taman sungai. Gerak/alpha di hidup() (fla.tsx)."""
    tulis = lambda nama, isi: (ASET / nama).write_text(isi, encoding="utf-8")
    riak = "".join(f'<path d="M{x + k * 240} {y}q30,-9 60,0t60,0" stroke="#ffffff" stroke-width="4" fill="none"/>'
                   for k in range(9) for x, y in ((0, 9), (130, 70), (60, 130)))
    tulis("OVL_Arus_Sungai.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="2160" height="170" viewBox="0 0 2160 170">'
          f'{riak}</svg>')
    tulis("OVL_Sungai_Keruh.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="170" viewBox="0 0 1920 170">'
          '<rect width="1920" height="170" fill="#7d6b3c"/></svg>')
    # dua salinan berjajar (3840) supaya geser modulo 1920 tidak terlihat sambungannya
    tulis("OVL_Sampah_Sungai.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="60" viewBox="0 0 3840 60">'
          + "".join(f'<g transform="translate({k * 1920 + dx} 0) scale({s})">{SAMPAH}</g>' for k in (0, 1) for dx, s in ((0, 0.8), (1000, 0.7)))
          + '</svg>')
    sayap = lambda naik: "".join(f'<path d="M{x} {y + 14}q14,{-14 if naik else 8} 28,0q14,{-14 if naik else 8} 28,0" stroke="#2f3640" stroke-width="5" fill="none" stroke-linecap="round"/>'
                                 for x, y in ((0, 0), (70, 26), (130, 8)))
    tulis("OVL_Burung_A.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="190" height="56" viewBox="0 0 190 56">{sayap(True)}</svg>')
    tulis("OVL_Burung_B.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="190" height="56" viewBox="0 0 190 56">{sayap(False)}</svg>')
    daun = "".join(f'<path d="M{x} {y + 12}q18,-16 36,0q-18,16 -36,0Z" fill="{c}"/>' for x, y, c in ((0, 0, "#6aa84f"), (260, 90, "#8bc34a"), (520, 30, "#4e8f3a")))
    tulis("OVL_Daun.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="560" height="120" viewBox="0 0 560 120">{daun}</svg>')
    data["ukuran"].update({"OVL_Arus_Sungai.svg": [2160, 170], "OVL_Sungai_Keruh.svg": [1920, 170], "OVL_Sampah_Sungai.svg": [3840, 60],
                           "OVL_Burung_A.svg": [190, 56], "OVL_Burung_B.svg": [190, 56], "OVL_Daun.svg": [560, 120]})
    kotor = {"Opening", "Scene_1", "Scene_2", "Scene_3", "Scene_7"}  # S7: memudar saat bebersih; Kartu_Akhir sudah bersih
    for nama, sc in data["scenes"].items():
        bg = next((l for l in sc["layers"] if l["nama"] == "BG"), None)
        if not bg or not any(e["n"].startswith("BG_Taman_Sungai") for k in bg["frames"] for e in k["el"]):
            continue
        sungai = lambda n: n.startswith("BG_Taman_Sungai")
        cerah = lambda n: sungai(n) and any(s in n for s in ("cerah", "pagi", "sore"))
        def lapis(nm, n, m, cocok=sungai, a=1):  # ikut kunci BG: hilang saat latar lain (kelas di S3) / mendung (burung)
            return {"nama": nm, "tipe": "", "induk": None, "frames": [
                kunci(k["i"], k["d"], [{"n": n, "m": m, "p": [0, 0], "a": a}] if any(cocok(e["n"]) for e in k["el"]) else [])
                for k in bg["frames"]]}
        baru = [lapis("Arus_Sungai", "OVL_Arus_Sungai.svg", [1, 0, 0, 1, 0, 636], a=0.5)]
        if nama in kotor:
            baru = [lapis("Sampah_Sungai", "OVL_Sampah_Sungai.svg", [1, 0, 0, 1, 0, 676]), *baru,
                    lapis("Sungai_Keruh", "OVL_Sungai_Keruh.svg", [1, 0, 0, 1, 0, 630], a=0.42)]
        # rumput, pohon, semak, bangku latar digambar lagi DI ATAS sungai: arus & sampah tidak menimpa pohon depan
        for k in bg["frames"]:
            for e in k["el"]:
                if sungai(e["n"]):
                    latar_depan(e["n"])
                    data["ukuran"][e["n"].replace(".svg", "_Depan.svg")] = [1920, 1080]
        depan = {"nama": "BG_Depan", "tipe": "", "induk": None, "frames": [
            kunci(k["i"], k["d"], [{"n": e["n"].replace(".svg", "_Depan.svg"), "m": [1, 0, 0, 1, 0, 0], "p": [0, 0]} for e in k["el"] if sungai(e["n"])])
            for k in bg["frames"]]}
        # burung & angin hanya saat cuaca cerah (di depan semuanya)
        baru = [lapis("Daun", "OVL_Daun.svg", [1.6, 0, 0, 1.6, 0, 300], cerah), lapis("Burung", "OVL_Burung_A.svg", [1, 0, 0, 1, 0, 160], cerah), depan, *baru]
        i = sc["layers"].index(bg)
        sc["layers"][i:i] = baru  # tepat di atas latar, di bawah tokoh & benda


def suasana(data):
    """Hujan di luar (S5, S6 sampai dissolve), sampah hanyut (S6), murid di kelas Bu Lia (S3), pesan akhir lebih besar.
    Gerak hujan/air/sampah ada di hidup() (fla.tsx), di sini hanya aset & layer diam. Semua SVG dibuat rapat dari (0,0)
    karena Animate memangkas ruang kosong saat impor."""
    tulis = lambda nama, isi: (ASET / nama).write_text(isi, encoding="utf-8")
    acak = __import__("random").Random(7)
    garis = [(0, 0)] + [(acak.uniform(10, 1910), acak.uniform(0, HUJAN)) for _ in range(70)]
    tetes = "".join(f'<path d="M{x + 8:.0f} {y + k * HUJAN:.0f}l-8 44"/>' for k in range((1080 + HUJAN) // HUJAN + 1) for x, y in garis)
    tulis("OVL_Hujan.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="{1080 + HUJAN}" viewBox="0 0 1920 {1080 + HUJAN}">'
          f'<g stroke="#e4edf5" stroke-width="2.5" stroke-linecap="round">{tetes}</g></svg>')  # tanpa opacity: Animate gagal impor; alpha di elemen
    tulis("PROP_Sampah_Hanyut.svg", f'<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="60" viewBox="0 0 1400 60">{SAMPAH}</svg>')
    data["ukuran"].update({"OVL_Hujan.svg": [1920, 1080 + HUJAN], "PROP_Sampah_Hanyut.svg": [1400, 60]})
    for nama in ("Scene_5", "Scene_6"):
        layers = data["scenes"][nama]["layers"]
        dur = data["scenes"][nama]["durasi"]
        atas = 1 if layers[0]["nama"] == "Dissolve" else 0  # dissolve ke taman cerah menutup hujan
        layers.insert(atas, {"nama": "Hujan", "tipe": "", "induk": None,
                             "frames": [kunci(0, dur, [{"n": "OVL_Hujan.svg", "m": [1, 0, 0, 1, 0, 0], "p": [0, 0], "a": 0.5}])]})
    # dua arus sampah (jauh & dekat, kecepatan beda) di atas air keruh: tetap terbaca sebagai sampah
    for nama in ("Scene_5", "Scene_6"):
        sc = data["scenes"][nama]
        i = next(i for i, l in enumerate(sc["layers"]) if l["nama"] == "Air_Depan")
        for lapis, y, s in (("Sampah_Hanyut", 730, 1), ("Sampah_Hanyut_Dekat", 800, 1.25)):
            sc["layers"].insert(i, {"nama": lapis, "tipe": "", "induk": None,
                                    "frames": [kunci(0, sc["durasi"], [{"n": "PROP_Sampah_Hanyut.svg", "m": [s, 0, 0, s, 0, y], "p": [0, 0]}])]})
    # Ibu Raka tetap terlihat di teras saat Raka dijemput perahu (664: ruang kosong di bawah sepatu, telapak tepat di lantai 640)
    s6 = data["scenes"]["Scene_6"]
    bg = next(i for i, l in enumerate(s6["layers"]) if l["nama"] == "BG")
    sk = 0.88  # sedikit lebih tinggi dari anak (0.7); kaki di lantai teras y=640 seperti Raka
    s6["layers"].insert(bg, {"nama": "Ibu", "tipe": "", "induk": None, "frames": [kunci(0, s6["durasi"], [
        {"n": "CHR_Ibu_I04_Memanggil.svg", "m": [sk, 0, 0, sk, PINTU_TERAS - sk * 347 / 2, 664 - sk * 596], "p": [0, 0]}])]})  # di ambang pintu

    # Murid dilihat dari belakang di depan kamera (gaya chibi seperti Raka/Dika): rambut beragam, kemeja SD berkerah,
    # sandaran kursi di depan bahu. Dua kepala aset terpisah supaya bisa menoleh/mengangguk (hidup() di fla.tsx).
    KULIT, SVG = "#f1c7a5", '<svg xmlns="http://www.w3.org/2000/svg" width="1050" height="300" viewBox="0 0 1050 300">'

    def badan(x, y):
        return (f'<path d="M{x - 120} 300Q{x - 116} {y + 120} {x} {y + 112}Q{x + 116} {y + 120} {x + 120} 300Z" fill="#fafafa" stroke="#d8d8d8" stroke-width="3"/>'
                f'<path d="M{x} {y + 118}V300" stroke="#e6e6e6" stroke-width="3"/>'  # lipatan punggung kemeja
                f'<path d="M{x - 42} {y + 112}Q{x} {y + 132} {x + 42} {y + 112}L{x + 38} {y + 98}Q{x} {y + 116} {x - 38} {y + 98}Z" fill="#ffffff" stroke="#cfcfcf" stroke-width="3"/>')

    def kursi(x):
        return (f'<rect x="{x - 104}" y="236" width="208" height="70" rx="14" fill="#a8703f"/>'
                f'<rect x="{x - 104}" y="236" width="208" height="16" rx="8" fill="#8a5a31"/>')

    def kepala(x, y, gaya):
        dasar = (f'<rect x="{x - 20}" y="{y + 84}" width="40" height="34" fill="{KULIT}"/>'
                 f'<ellipse cx="{x - 62}" cy="{y + 54}" rx="12" ry="16" fill="{KULIT}"/><ellipse cx="{x + 62}" cy="{y + 54}" rx="12" ry="16" fill="{KULIT}"/>')
        if gaya == "jabrik":  # pendek hitam, ujung jabrik seperti Raka
            return (dasar + f'<ellipse cx="{x}" cy="{y + 42}" rx="66" ry="66" fill="#1d1a1a"/>'
                    f'<path d="M{x - 62} {y + 22}L{x - 52} {y - 16}L{x - 30} {y + 2}L{x - 16} {y - 30}L{x + 4} {y - 4}L{x + 22} {y - 28}L{x + 34} {y + 2}L{x + 56} {y - 14}L{x + 64} {y + 24}Z" fill="#1d1a1a"/>'
                    f'<path d="M{x - 30} {y + 30}Q{x - 6} {y + 18} {x + 18} {y + 34}" stroke="#3a3434" stroke-width="5" fill="none" stroke-linecap="round"/>')
        if gaya == "cepol":  # rambut panjang dicepol di atas kepala, berikat rambut merah muda
            return (dasar + f'<ellipse cx="{x}" cy="{y + 46}" rx="66" ry="66" fill="#2a2320"/>'
                    f'<circle cx="{x}" cy="{y - 4}" r="30" fill="#2a2320"/>'
                    f'<path d="M{x - 26} {y + 20}Q{x} {y + 30} {x + 26} {y + 20}" stroke="#e85d75" stroke-width="9" fill="none" stroke-linecap="round"/>'
                    f'<path d="M{x - 40} {y + 56}Q{x} {y + 40} {x + 40} {y + 56}" stroke="#463b36" stroke-width="5" fill="none" stroke-linecap="round"/>')
        if gaya == "kuncir":  # kuncir kuda: ikat rambut biru di belakang atas kepala, ekor rambut menjuntai ke punggung
            return (dasar + f'<ellipse cx="{x}" cy="{y + 44}" rx="66" ry="66" fill="#2a2320"/>'
                    f'<path d="M{x - 40} {y + 40}Q{x} {y + 24} {x + 40} {y + 40}" stroke="#463b36" stroke-width="5" fill="none" stroke-linecap="round"/>'
                    f'<path d="M{x - 20} {y + 6}Q{x - 40} {y + 90} {x - 14} {y + 150}Q{x - 4} {y + 176} {x + 10} {y + 186}Q{x + 2} {y + 160} {x + 16} {y + 132}Q{x + 34} {y + 70} {x + 20} {y + 6}Z" fill="#1a1412"/>'
                    f'<path d="M{x - 4} {y + 30}Q{x - 14} {y + 90} {x - 2} {y + 140}" stroke="#4a3d37" stroke-width="4" fill="none" stroke-linecap="round"/>'
                    f'<rect x="{x - 24}" y="{y - 2}" width="48" height="18" rx="9" fill="#3d8bfd" stroke="#2364c4" stroke-width="3"/>')
        if gaya == "cokelat":  # pendek cokelat tua dengan jambul kecil di ubun-ubun
            return (dasar + f'<ellipse cx="{x}" cy="{y + 44}" rx="66" ry="66" fill="#5b3a24"/>'
                    f'<path d="M{x - 8} {y - 18}Q{x + 26} {y - 30} {x + 18} {y}Q{x + 6} {y - 10} {x - 8} {y - 18}Z" fill="#5b3a24"/>'
                    f'<path d="M{x - 34} {y + 26}Q{x} {y + 12} {x + 30} {y + 28}" stroke="#76503a" stroke-width="5" fill="none" stroke-linecap="round"/>')
        # kerudung putih menjuntai ke bahu (tidak dipakai lagi: dari belakang terbaca kepala putih polos)
        return (f'<path d="M{x - 80} {y + 52}Q{x - 80} {y - 36} {x} {y - 36}Q{x + 80} {y - 36} {x + 80} {y + 52}Q{x + 92} {y + 124} {x + 112} {y + 152}'
                f'H{x - 112}Q{x - 92} {y + 124} {x - 80} {y + 52}Z" fill="#fbfbfb" stroke="#bdbdbd" stroke-width="4"/>'
                f'<path d="M{x - 52} {y + 30}Q{x - 40} {y + 100} {x - 70} {y + 140}M{x + 52} {y + 30}Q{x + 40} {y + 100} {x + 70} {y + 140}" stroke="#d4d4d4" stroke-width="4" fill="none" stroke-linecap="round"/>'
                f'<path d="M{x - 30} {y + 90}Q{x} {y + 130} {x + 30} {y + 90}" stroke="#d4d4d4" stroke-width="4" fill="none" stroke-linecap="round"/>')

    MURID = ((120, 32, "cepol"), (390, 52, "kuncir"), (660, 36, "jabrik"), (930, 44, "cokelat"))
    GERAK = {120: "OVL_Murid_Kepala_A.svg", 930: "OVL_Murid_Kepala_B.svg"}  # menoleh / mengangguk
    isi = "".join(badan(x, y) + ("" if x in GERAK else kepala(x, y, g)) + kursi(x) for x, y, g in MURID)
    tulis("OVL_Murid_Kelas.svg", f'{SVG}{isi}</svg>')
    data["ukuran"]["OVL_Murid_Kelas.svg"] = [1050, 300]
    for x, y, g in MURID:
        if x in GERAK:
            tulis(GERAK[x], f'{SVG}{kepala(x, y, g)}</svg>')
            data["ukuran"][GERAK[x]] = [1050, 300]
    s3 = data["scenes"]["Scene_3"]
    bg = next(l for l in s3["layers"] if l["nama"] == "BG")
    kelas = next(k for k in bg["frames"] if any(e["n"] == "BG_Kelas.svg" for e in k["el"]))
    a, b = kelas["i"], kelas["i"] + kelas["d"]
    el = lambda alfa: [{"n": n, "m": [1, 0, 0, 1, 720, 700], "p": [0, 0], "a": alfa}  # kepala di atas kotak subtitle
                       for n in ("OVL_Murid_Kelas.svg", *GERAK.values())]
    s3["layers"].insert(0, {"nama": "Murid", "tipe": "", "induk": None, "frames": [
        kunci(0, a, []), kunci(a, 14, el(0), "motion"), kunci(a + 14, b - a - 28, el(1)), kunci(b - 14, 14, el(1), "motion"),
        kunci(b, 1, el(0)), kunci(b + 1, s3["durasi"] - b - 1, [])]})

    # Pesan akhir: kartu lebih besar, di tengah langit (warga berdiri di kiri/kanan bawah)
    tulis("KARTU_Akhir_Teks_Besar.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="330" viewBox="0 0 1240 330">'
          '<rect width="1240" height="330" rx="48" fill="#ffffff" opacity="0.92"/>'
          '<text x="620" y="140" font-family="Segoe UI" font-weight="bold" font-size="64" fill="#264653" text-anchor="middle">Yuk, buang sampah di tempatnya!</text>'
          '<text x="620" y="268" font-family="Segoe UI" font-weight="bold" font-size="96" fill="#e76f51" text-anchor="middle">One for all.</text></svg>')
    data["ukuran"]["KARTU_Akhir_Teks_Besar.svg"] = [1240, 330]
    # Kartu kelompok: menggantikan kartu pesan di paruh kedua kartu akhir (pergantian diatur hidup())
    nama_anggota = (("Mahardika Yumna W.", "K3525032"), ("Muhammad Nur Arif", "K3525034"),
                    ("Aksya Nayla Fitriana", "K3525047"), ("Arindya Aulia Wardah", "K3525050"))
    tulis("KARTU_Kelompok.svg", '<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="440" viewBox="0 0 1240 440">'
          '<rect width="1240" height="440" rx="48" fill="#ffffff" opacity="0.94"/>'
          '<text x="620" y="88" font-family="Segoe UI" font-weight="bold" font-size="62" fill="#264653" text-anchor="middle">Kelompok 3 · Kelas B</text>'
          '<text x="620" y="142" font-family="Segoe UI" font-size="34" fill="#e76f51" text-anchor="middle">UAS Teknik Animasi 2D</text>'
          + "".join(f'<text x="620" y="{212 + i * 56}" font-family="Segoe UI" font-size="40" fill="#264653" text-anchor="middle">{n} ({nim})</text>'
                    for i, (n, nim) in enumerate(nama_anggota)) + '</svg>')
    data["ukuran"]["KARTU_Kelompok.svg"] = [1240, 440]
    kartu = data["scenes"]["Kartu_Akhir"]
    i = next(i for i, l in enumerate(kartu["layers"]) if l["nama"] == "Pesan")
    kartu["layers"].insert(i, {"nama": "Kelompok", "tipe": "", "induk": None, "frames": [
        kunci(0, kartu["durasi"], [{"n": "KARTU_Kelompok.svg", "m": [1, 0, 0, 1, 340, 180], "p": [0, 0], "a": 1}])]})
    pesan = next(l for l in data["scenes"]["Kartu_Akhir"]["layers"] if l["nama"] == "Pesan")
    for k in pesan["frames"]:
        for e in k["el"]:
            e.update(n="KARTU_Akhir_Teks_Besar.svg", m=[1, 0, 0, 1, 340, 300])


def kamar_dekor(data):
    """S4: kamar anak tidak polos lagi: motif dinding, poster basket (Raka suka melempar), jam 06.00 (dibangunkan pagi),
    stiker bintang, tas sekolah di gantungan dekat pintu, rak buku. Satu SVG 1920x1080 (kanvas transparan menjaga posisi
    saat diimpor Animate), di atas BG & di bawah pintu/air/tokoh."""
    garis = "".join(f'<rect x="{x}" y="0" width="18" height="810" fill="#ffffff" opacity="0.045"/>'
                    for x in [*range(0, 1230, 64), *range(1680, 1920, 64)])
    bintang = "".join(f'<path d="M{x} {y - 12}l4 8 9 1-7 6 2 9-8-5-8 5 2-9-7-6 9-1Z" fill="#ffe27a" opacity="0.55"/>'
                      for x, y in ((520, 140), (610, 210), (760, 120), (930, 190), (1080, 130), (1760, 150), (1850, 240)))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">'
           '<rect width="1920" height="1080" fill="#ffffff" opacity="0.004"/>' + garis + bintang +
           # poster basket di atas kasur
           '<rect x="600" y="250" width="250" height="190" rx="8" fill="#f4e3c3" stroke="#8a6a48" stroke-width="8"/>'
           '<circle cx="725" cy="330" r="52" fill="#e8892b"/><path d="M673 330H777M725 278V382M688 293Q725 330 688 367M762 293Q725 330 762 367" stroke="#5a3214" stroke-width="5" fill="none"/>'
           '<text x="725" y="420" font-family="Segoe UI" font-weight="bold" font-size="26" fill="#2f4a6e" text-anchor="middle">THREE POINT!</text>'
           # jam dinding 06.00
           '<circle cx="1000" cy="200" r="56" fill="#fdfaf2" stroke="#6b4a2e" stroke-width="8"/>'
           + "".join(f'<circle cx="{1000 + 42 * __import__("math").sin(k * 0.5236):.1f}" cy="{200 - 42 * __import__("math").cos(k * 0.5236):.1f}" r="4" fill="#6b4a2e"/>' for k in range(12)) +
           '<path d="M1000 200V158M1000 200V232" stroke="#2b2b2b" stroke-width="7" stroke-linecap="round"/><circle cx="1000" cy="200" r="6" fill="#d9534f"/>'
           # gantungan + tas sekolah navy (sama dengan tas Raka) di samping pintu
           '<rect x="388" y="330" width="60" height="10" rx="4" fill="#8a6a48"/><path d="M418 340q-22 10 -18 34" stroke="#24395A" stroke-width="7" fill="none"/>'
           '<path d="M380 372Q382 352 420 352Q458 352 460 372L466 470Q462 488 420 488Q378 488 374 470Z" fill="#2F4A6E" stroke="#1E3048" stroke-width="4"/>'
           '<path d="M388 420Q420 410 452 420L450 462Q420 472 390 462Z" fill="#40618C"/>'
           # rak buku di dinding kanan
           '<rect x="1710" y="430" width="190" height="14" fill="#8a6a48"/>'
           + "".join(f'<rect x="{x}" y="{430 - h}" width="22" height="{h}" fill="{c}"/>' for x, h, c in
                     ((1722, 70, "#d9534f"), (1746, 60, "#2a9d8f"), (1770, 76, "#e9c46a"), (1794, 54, "#6d8bd1")))
           + '<path d="M1840 430l18-50 18 50Z" fill="#f2c14e"/><rect x="1846" y="420" width="24" height="10" fill="#b8862e"/></svg>')
    (ASET / "OVL_Kamar_Dekor.svg").write_text(svg, encoding="utf-8")
    data["ukuran"]["OVL_Kamar_Dekor.svg"] = [1920, 1080]
    sc = data["scenes"]["Scene_4"]
    bg = next(i for i, l in enumerate(sc["layers"]) if l["nama"] == "BG")
    sc["layers"].insert(bg, {"nama": "Dekor", "tipe": "", "induk": None,
                             "frames": [kunci(0, sc["durasi"], [{"n": "OVL_Kamar_Dekor.svg", "m": [1, 0, 0, 1, 0, 0], "p": [0, 0]}])]})


def beri_kanvas(data):
    """Animate memangkas ruang kosong SVG saat impor (titik asal bergeser). Kanvas transparan penuh seperti di pose CHR_
    menjaga titik asal = (0,0) SVG. Perlu juga isi lain tanpa opacity: SVG yang SELURUH isinya ber-opacity gagal diimpor."""
    for nama in ("OVL_Arus_Sungai.svg", "OVL_Sampah_Sungai.svg", "OVL_Burung_A.svg", "OVL_Burung_B.svg", "OVL_Daun.svg",
                 "OVL_Hujan.svg", "PROP_Sampah_Hanyut.svg", "OVL_Murid_Kelas.svg",
                 "OVL_Murid_Kepala_A.svg", "OVL_Murid_Kepala_B.svg"):
        f = ASET / nama
        teks = f.read_text(encoding="utf-8")
        if 'id="Kanvas"' in teks:
            continue
        w, h = data["ukuran"][nama]
        i = teks.index(">") + 1
        f.write_text(teks[:i] + f'<rect id="Kanvas" width="{w}" height="{h}" fill="#ffffff" opacity="0.004"/>' + teks[i:], encoding="utf-8")


def kamar_hujan(data):
    """S4: hujan turun di balik kaca jendela (kaca BG_Kamar_Malam x1250-1650, y190-550) lewat layer mask seukuran kaca;
    gerak hujan & tirai tertiup angin di hidup() (fla.tsx). Mask & isi berurutan (mask tepat di atas) seperti aturan Animate."""
    acak = __import__("random").Random(11)
    P = 120  # periode tegak pola hujan jendela
    garis = [(0, 0)] + [(acak.uniform(8, 392), acak.uniform(0, P)) for _ in range(26)]
    tetes = "".join(f'<path d="M{x + 6:.0f} {y + k * P:.0f}l-6 34"/>' for k in range((360 + P) // P + 1) for x, y in garis)
    (ASET / "OVL_Hujan_Jendela.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="420" height="{360 + 2 * P}" viewBox="0 0 420 {360 + 2 * P}">'
        f'<rect id="Kanvas" width="420" height="{360 + 2 * P}" fill="#ffffff" opacity="0.004"/>'
        f'<g stroke="#b9cde3" stroke-width="3" stroke-linecap="round">{tetes}</g></svg>', encoding="utf-8")
    data["ukuran"]["OVL_Hujan_Jendela.svg"] = [420, 360 + 2 * P]
    sc = data["scenes"]["Scene_4"]
    i = next(i for i, l in enumerate(sc["layers"]) if l["nama"] == "Dekor")  # di bawah tirai & dekor, di atas latar
    sc["layers"][i:i] = [
        {"nama": "Mask_Jendela", "tipe": "mask", "induk": None, "frames": [kunci(0, sc["durasi"], [{"rect": [1250, 190, 400, 360], "warna": "#000000"}])]},
        {"nama": "Hujan_Jendela", "tipe": "", "induk": i, "frames": [kunci(0, sc["durasi"], [{"n": "OVL_Hujan_Jendela.svg", "m": [1, 0, 0, 1, 1240, 70], "p": [0, 0], "a": 0.8}])]}]


def hadap(data):
    """Tokoh utama menoleh 3/4 ke arah tokoh lain di frame yang sama (pose depan -> _S kanan / _SK kiri, siklus_jalan.samping).
    Pose berjalan (siklus jalan sendiri), pose diputar (Raka tidur) dan tokoh sendirian tetap menghadap depan."""
    from siklus_jalan import bergerak, samping
    utama = {"Raka", "Dika", "Pak_Ivan", "Bu_Lia", "Ibu", "Pendayung"}
    jalan, buatan = set(bergerak(data)), {}
    pusat = lambda e: e["m"][4] + e["m"][0] * data["ukuran"].get(e["n"], [300, 550])[0] / 2
    def tokoh_pada(layer, i):
        k = next((k for k in layer["frames"] if k["i"] <= i < k["i"] + k["d"]), None)
        return [e for e in (k["el"] if k else []) if "n" in e and e["n"].startswith("CHR_")]
    for sc in data["scenes"].values():
        lapis = [l for l in sc["layers"] if l["nama"] in utama]
        for l in lapis:
            for k in l["frames"]:
                lain = [pusat(e) for l2 in lapis if l2 is not l for e in tokoh_pada(l2, k["i"])]
                for e in k["el"]:
                    if "n" not in e or not e["n"].startswith("CHR_") or e["n"] in jalan or e["m"][1] or not lain:
                        continue
                    d = sum(lain) / len(lain) - pusat(e)
                    if abs(d) < 60:
                        continue
                    arah = (1 if d > 0 else -1) * (1 if e["m"][0] > 0 else -1)  # pose dicerminkan: kanan lokal = kiri layar
                    kunci_ = (e["n"], arah)
                    if kunci_ not in buatan:
                        buatan[kunci_] = samping(e["n"], arah)
                        if buatan[kunci_]:
                            data["ukuran"][buatan[kunci_]] = data["ukuran"][e["n"]]
                    if buatan[kunci_]:
                        e["n"] = buatan[kunci_]
    print("hadap 3/4:", len([v for v in buatan.values() if v]), "varian")


def sambung_s5_s6(data):
    """S5 -> S6 tanpa tokoh muncul tiba-tiba: Dika sudah ikut di perahu sejak perahu masuk di S5 (posisi relatif perahu
    sama dengan awal S6), dan Ibu keluar dari pintu (dari dalam rumah yang gelap ke ambang) saat perahu tiba."""
    s5, s6 = data["scenes"]["Scene_5"], data["scenes"]["Scene_6"]
    L6 = {l["nama"]: l for l in s6["layers"]}
    l5 = s5["layers"]
    perahu5 = next(l for l in l5 if l["nama"] == "Perahu")
    p6 = next(k for k in L6["Perahu"]["frames"] if k["el"])["el"][0]["m"]
    dika6 = next(k for k in L6["Dika"]["frames"] if k["el"])["el"][0]
    dx, dy = dika6["m"][4] - p6[4], dika6["m"][5] - p6[5]
    dika = [kunci(k["i"], k["d"], [dict(dika6, m=[*dika6["m"][:4], k["el"][0]["m"][4] + dx, k["el"][0]["m"][5] + dy])] if k["el"] else [],
                  k["tw"], k["ease"]) for k in perahu5["frames"]]
    l5.insert(l5.index(perahu5) + 1, {"nama": "Dika", "tipe": "", "induk": None, "frames": dika})  # di belakang bibir perahu
    ibu6 = L6["Ibu"]["frames"][0]["el"][0]
    sk, (w, h) = ibu6["m"][0], data["ukuran"][ibu6["n"]]
    kaki_x, kaki_y = ibu6["m"][4] + sk * w / 2, ibu6["m"][5] + sk * h
    dalam = dict(ibu6, m=[sk * 0.88, 0, 0, sk * 0.88, kaki_x - sk * 0.88 * w / 2, kaki_y - 6 - sk * 0.88 * h], a=0)
    datang, lama = 640, 24  # perahu sudah terlihat datang (masuk FLA 600); bagian 528-680 berkecepatan normal: 1 detik
    bg = next(i for i, l in enumerate(l5) if l["nama"] == "BG")
    l5.insert(bg, {"nama": "Ibu", "tipe": "", "induk": None, "frames": [
        kunci(0, datang, []), kunci(datang, lama, [dalam], "motion", 60), kunci(datang + lama, s5["durasi"] - datang - lama, [dict(ibu6)])]})


def squash_mendarat(data):
    """Prinsip squash & stretch saat sampah mendarat: layer statis (satu kunci) dipecah jadi diam -> 4 tween pendek
    (memipih, memanjang, sedikit memipih, normal) -> diam. Berporos di alas: tong = dasar gambar, semak = alas tumpukan
    sampah (gambar semak selebar layar). Momen = kunci terakhir layer Gelas (pas dengan sfx masuk_tong / masuk_semak)."""
    urutan = ((0, 1, 1), (2, 1.10, 0.86), (4, 0.96, 1.06), (6, 1.01, 0.98), (9, 1, 1))  # (frame, sx, sy)
    for scene, nama, impact, poros in (("Opening", "Tempat_Sampah", 275, None), ("Scene_1", "Sampah_Semak", 262, (400, 880)),
                                       ("Scene_7", "Tempat_Sampah", 367, None)):
        sc = data["scenes"][scene]
        l = next(l for l in sc["layers"] if l["nama"] == nama)
        assert len(l["frames"]) == 1, (scene, nama)
        el = l["frames"][0]["el"]
        def skala(sx, sy):
            out = []
            for e in el:
                a, b, c, d, tx, ty = e["m"]
                w, h = data["ukuran"][e["n"]]
                px, py = poros or (a * w / 2 + c * h + tx, b * w / 2 + d * h + ty)
                out.append(dict(e, m=[a * sx, b * sy, c * sx, d * sy, px + (tx - px) * sx, py + (ty - py) * sy]))
            return out
        frames = [kunci(0, impact, el)]
        for (f0, sx, sy), (f1, _, _) in zip(urutan, urutan[1:]):
            frames.append(kunci(impact + f0, f1 - f0, skala(sx, sy), "motion", 50))
        frames.append(kunci(impact + urutan[-1][0], sc["durasi"] - impact - urutan[-1][0], el))
        l["frames"] = frames


def transisi_s7(data):
    """S7: potongan keras (anak-anak memungut di semak -> sudah berdiri, Pak Ivan tiba-tiba di tong) diganti dip
    terang singkat tanda waktu berlalu, lalu Pak Ivan berjalan masuk dari kanan layar (siklus jalan dari siklus_jalan.py)."""
    sc = data["scenes"]["Scene_7"]
    ivan = next(l for l in sc["layers"] if l["nama"] == "Pak_Ivan")["frames"]
    k = next(i for i, f in enumerate(ivan) if f["el"])  # potongan = Pak Ivan pertama muncul (FLA 144)
    potong, tiba, el = ivan[k]["i"], 36, ivan[k]["el"][0]  # 1,5 detik; berdiri sebelum Antisipasi (FLA 190)
    w = data["ukuran"][el["n"]][0] * abs(el["m"][0])
    luar = dict(el, m=[*el["m"][:4], 1920 + w + 20 if el["m"][0] < 0 else 1940, el["m"][5]])  # seluruh badan di luar kanan
    assert ivan[k]["d"] > tiba + 6, ivan[k]
    ivan[k:k + 1] = [kunci(potong, tiba, [luar], "motion", 60), kunci(potong + tiba, ivan[k]["d"] - tiba, [el])]
    (ASET / "OVL_Terang.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">'
          '<rect width="1920" height="1080" fill="#fff8ec"/></svg>', encoding="utf-8")
    data["ukuran"]["OVL_Terang.svg"] = [1920, 1080]
    terang = lambda a: [{"n": "OVL_Terang.svg", "m": [1, 0, 0, 1, 0, 0], "p": [0, 0], "a": a}]
    masuk = 9  # FLA 135-144 ~ 6 frame video (timeline FLA dipercepat sebelum potongan), keluar 6 frame
    sc["layers"].insert(0, {"nama": "Terang", "tipe": "", "induk": None, "frames": [
        kunci(0, potong - masuk, []), kunci(potong - masuk, masuk, terang(0), "motion"), kunci(potong, 6, terang(1), "motion"),
        kunci(potong + 6, 1, terang(0)), kunci(potong + 7, sc["durasi"] - potong - 7, [])]})


def garis_kejut(data):
    """Garis kejut ala komik di belakang Dika untuk "KAN UDAH KUBILANG!" (s6_03, FLA 231). Satu kunci sepanjang S6;
    alpha & denyut diatur hidup() dari kameraPada (waktu video). Tanpa atribut opacity di isi (Animate gagal impor)."""
    import math
    R, isi = 500, []
    for i in range(28):
        t, lebar = 2 * math.pi * i / 28, 0.05 if i % 2 else 0.035
        r0 = 230 if i % 2 else 270
        pt = [(R + r0 * math.cos(t - lebar), R + r0 * math.sin(t - lebar)), (R + 490 * math.cos(t), R + 490 * math.sin(t)),
              (R + r0 * math.cos(t + lebar), R + r0 * math.sin(t + lebar))]
        isi.append(f'<polygon points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in pt)}" fill="{"#ffffff" if i % 2 else "#ffd84d"}" stroke="#3a3a3a" stroke-width="3"/>')
    (ASET / "OVL_Garis_Kejut.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000" viewBox="0 0 1000 1000">'
        f'<rect id="Kanvas" width="1000" height="1000" fill="#ffffff" opacity="0.004"/>{"".join(isi)}</svg>', encoding="utf-8")
    data["ukuran"]["OVL_Garis_Kejut.svg"] = [1000, 1000]
    sc = data["scenes"]["Scene_6"]
    dika = next(l for l in sc["layers"] if l["nama"] == "Dika")
    e = next(k for k in dika["frames"] if k["i"] <= 231 < k["i"] + k["d"])["el"][0]
    w, h = data["ukuran"][e["n"]]
    cx, cy = e["m"][0] * w / 2 + e["m"][4], e["m"][3] * h * 0.3 + e["m"][5]
    pendayung = next(l for l in sc["layers"] if l["nama"] == "Pendayung")  # di belakang semua tokoh & perahu
    sc["layers"].insert(sc["layers"].index(pendayung) + 1, {"nama": "Garis_Kejut", "tipe": "", "induk": None, "frames": [
        kunci(0, sc["durasi"], [{"n": "OVL_Garis_Kejut.svg", "m": [1, 0, 0, 1, cx - R, cy - R], "p": [0, 0], "a": 1}])]})


PINTU_TERAS = 480  # tengah pintu rumah Raka di BG_Teras_Banjir_Dekat (x 360-600, y 92-640)


def teras_dekat(data):
    """Latar S5/S6 baru: teras rumah Raka dari dekat dengan skala tokoh (anak 388 px, Ibu 524 px, kaki di y=640):
    pintu 548 px, jendela bergorden, lampu, pot; di kejauhan rumah tetangga terendam, tiang listrik, pagar tenggelam.
    Raka (S5) keluar dari pintu menuju tepi teras, bukan langsung berdiri di sana."""
    riak = "".join(f'<path d="M{x} {y}q26,-8 52,0t52,0" stroke="#b89a76" stroke-width="4" fill="none" opacity="0.7"/>'
                   for x, y in ((1250, 760), (1500, 830), (1750, 770), (1320, 930), (1660, 990), (200, 820), (560, 900), (860, 980), (120, 1010)))
    tetangga = lambda x, y, s, dinding, atap: (
        f'<g transform="translate({x} {y}) scale({s})"><rect x="0" y="-170" width="250" height="170" fill="{dinding}"/>'
        f'<polygon points="-22,-165 125,-260 272,-165" fill="{atap}"/><rect x="30" y="-130" width="56" height="46" fill="#9cb7c9"/>'
        f'<rect x="164" y="-130" width="56" height="46" fill="#9cb7c9"/><rect x="100" y="-95" width="50" height="95" fill="#6d4c33"/></g>')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080"><defs>'
           '<linearGradient id="lgt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7d8ca0"/><stop offset="1" stop-color="#c7d0da"/></linearGradient>'
           '<linearGradient id="air" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#957556"/><stop offset="1" stop-color="#6c5038"/></linearGradient>'
           '<linearGradient id="dalam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffe2a8"/><stop offset="1" stop-color="#b98b55"/></linearGradient></defs>'
           '<rect width="1920" height="720" fill="url(#lgt)"/>'
           '<g fill="#6f7c8e" opacity="0.8"><ellipse cx="1350" cy="120" rx="190" ry="50"/><ellipse cx="1600" cy="90" rx="150" ry="42"/><ellipse cx="1800" cy="170" rx="170" ry="46"/></g>'
           '<path d="M1100 560Q1300 470 1520 540T1920 520V640H1100Z" fill="#5d7a5a"/>'
           '<g transform="translate(1700 560) scale(0.6)"><rect x="-14" y="-20" width="28" height="140" fill="#5b3d26"/><circle cy="-90" r="90" fill="#3f6b3a"/><circle cx="-70" cy="-40" r="65" fill="#3f6b3a"/><circle cx="70" cy="-40" r="65" fill="#4a7d43"/></g>'
           + tetangga(1250, 640, 0.95, "#e6dcc5", "#8f4a3a") + tetangga(1580, 630, 0.7, "#d5e0c8", "#4f6f93") +
           '<path d="M1470 240V700" stroke="#55493e" stroke-width="12"/><path d="M1430 270H1510" stroke="#55493e" stroke-width="8"/>'
           '<path d="M1470 270Q1700 330 1920 290M1470 270Q1320 320 1190 290" stroke="#2f2a26" stroke-width="3" fill="none"/>'
           '<rect y="600" width="1920" height="480" fill="url(#air)"/>'
           + "".join(f'<rect x="{x}" y="628" width="14" height="46" fill="#e9e3d6"/>' for x in range(1180, 1920, 58)) +
           '<rect x="1180" y="640" width="740" height="8" fill="#e9e3d6"/>' + riak +
           # rumah Raka: atap/lisplang, dinding, pilar
           '<rect width="1190" height="640" fill="#f1e2c2"/><rect y="590" width="1190" height="50" fill="#d9c39c"/>'
           + "".join(f'<path d="M0 {y}H1190" stroke="#e5d3ae" stroke-width="3"/>' for y in range(140, 590, 70)) +
           '<polygon points="-10,0 1230,0 1210,62 -10,62" fill="#b5533c"/><rect x="-10" y="58" width="1230" height="22" fill="#7a3b2b"/>'
           # pintu terbuka (ke dalam rumah yang terang) + kusen
           '<rect x="340" y="76" width="280" height="564" fill="#5e4129"/><rect x="360" y="92" width="240" height="548" fill="url(#dalam)"/>'
           '<path d="M360 92L412 110V622L360 640Z" fill="#8b5a35"/><rect x="360" y="560" width="240" height="80" fill="#a07b55" opacity="0.6"/>'
           # lampu dinding & nomor rumah
           '<rect x="652" y="150" width="34" height="46" rx="8" fill="#fff3c4" stroke="#6b4a2e" stroke-width="5"/><circle cx="669" cy="173" r="40" fill="#fff3c4" opacity="0.25"/>'
           '<rect x="648" y="236" width="44" height="30" rx="4" fill="#2f4a6e"/><text x="670" y="258" font-family="Arial" font-size="20" fill="#fff" text-anchor="middle">12</text>'
           # jendela bergorden
           '<rect x="730" y="180" width="320" height="290" fill="#6b4a2e"/><rect x="746" y="196" width="288" height="258" fill="#a9c6dc"/>'
           '<path d="M760 210L840 300M900 210L980 300" stroke="#e4f0f8" stroke-width="10" opacity="0.6"/>'
           '<path d="M746 196H830Q800 330 812 454H746Z" fill="#e08a9a"/><path d="M1034 196H950Q980 330 968 454H1034Z" fill="#e08a9a"/>'
           '<rect x="890" y="196" width="0" height="258"/><rect x="720" y="468" width="340" height="16" fill="#7a5a3c"/>'
           # pilar teras
           '<rect x="1150" y="70" width="56" height="600" fill="#e8d5ae"/><rect x="1138" y="620" width="80" height="52" fill="#cdb68c"/>'
           # pot tanaman
           '<path d="M150 560h120l-14 80h-92Z" fill="#c0663e"/><g fill="#4f9a45"><ellipse cx="210" cy="520" rx="30" ry="62" transform="rotate(-25 210 520)"/>'
           '<ellipse cx="210" cy="510" rx="26" ry="70"/><ellipse cx="210" cy="520" rx="30" ry="62" transform="rotate(25 210 520)"/></g>'
           # lantai teras, tepi, anak tangga
           '<rect y="640" width="1230" height="56" fill="#cbb48f"/>' + "".join(f'<path d="M{x} 640V696" stroke="#b39c78" stroke-width="3"/>' for x in range(90, 1230, 120)) +
           '<rect y="694" width="1236" height="16" fill="#9e8662"/>'
           '<path d="M0 740Q400 724 820 742T1240 736" stroke="#d6bd98" stroke-width="5" fill="none" opacity="0.7"/></svg>')
    (ASET / "BG_Teras_Banjir_Dekat.svg").write_text(svg, encoding="utf-8")
    data["ukuran"]["BG_Teras_Banjir_Dekat.svg"] = [1920, 1080]
    for nama in ("Scene_5", "Scene_6"):
        for l in data["scenes"][nama]["layers"]:
            for k in l["frames"]:
                for e in k["el"]:
                    if e.get("n") == "BG_Teras_Banjir.svg":
                        e["n"] = "BG_Teras_Banjir_Dekat.svg"
    # S5: Raka berjalan keluar dari pintu ke depan jendela (siklus jalan otomatis, siklus_jalan.py)
    raka = next(l for l in data["scenes"]["Scene_5"]["layers"] if l["nama"] == "Raka")
    awal = raka["frames"][0]
    tujuan = awal["el"][0]["m"]
    keluar = dict(awal["el"][0], m=[*tujuan[:4], PINTU_TERAS - tujuan[0] * 346 / 2, tujuan[5]])
    raka["frames"][0:1] = [kunci(0, 24, [keluar]), kunci(24, 120, [keluar], "motion"), kunci(144, awal["d"] - 144, awal["el"])]


def duduk_perahu(data):
    # Sembunyikan sepatu di balik lambung dan beri jarak antara wajah anak.
    for layer in data["scenes"]["Scene_6"]["layers"]:
        if layer["nama"] in ("Raka", "Dika", "Pendayung"):
            for frame in layer["frames"]:
                for el in frame["el"]:
                    el["m"][5] += 24
                    el["m"][4] += {"Raka": -14, "Dika": 14, "Pendayung": 0}[layer["nama"]]


def main():
    data = json.loads((ROOT / "src/fla_timeline.json").read_text(encoding="utf-8"))
    for n, scene in data["scenes"].items():
        for layer in scene["layers"]:
            name = layer["nama"]
            costume = None
            if name == "Raka" and n in ("Scene_1", "Scene_2", "Scene_3"):
                costume = "Tas"
            elif name == "Raka" and n in ("Scene_4", "Scene_5", "Scene_6"):
                costume = "Piyama"
            elif name == "Dika" and n == "Scene_6":
                costume = "Pelampung"
            elif name in ("Dika", "Raka") and n == "Scene_7":
                costume = "Kasual"
            if costume is None:
                continue
            for frame in layer["frames"]:
                for el in frame["el"]:
                    source = el["n"]
                    revised = source.replace(".svg", f"_{costume}.svg")
                    if revised not in data["ukuran"]:
                        variant(source, costume)
                        data["ukuran"][revised] = data["ukuran"][source]
                    el["n"] = revised
    def add_layer(scene_name, before, name, frames):
        layers = data["scenes"][scene_name]["layers"]
        index = next(i for i, layer in enumerate(layers) if layer["nama"] == before)
        layers.insert(index, {"nama": name, "tipe": "", "induk": None, "frames": frames})

    def frame(i, duration, *symbols):
        return {"i": i, "d": duration, "tw": None, "ease": 0,
                "el": [{"n": name, "m": matrix, "p": [0, 0]} for name, matrix in symbols]}

    # Teman-teman figuran: pose memungut dengan kemeja warna lain (tanpa acuan Figma khusus).
    friends = []
    for pose, color in (("CHR_Raka_K11_Memungut.svg", "#D9824E"), ("CHR_Dika_K09_Memungut.svg", "#7A7FC0")):
        name = variant(pose, "Kasual", warna=color, akhiran="Teman")
        data["ukuran"][name] = data["ukuran"][pose]
        friends.append(name)
    add_layer("Scene_7", "BG", "Teman_Bersih", [frame(0, 480, (friends[0], [.42, 0, 0, .42, 1080, 727]), (friends[1], [-.38, 0, 0, .38, 1640, 650]))])
    school_friends = []
    for pose, x, t in (("CHR_Dika_K02_Tepuk.svg", 1370, .41), ("CHR_Raka_K02_Kagum.svg", 1500, .37)):
        school_friends.append((pose, [t, 0, 0, t, x, 886 - 554 * t]))
    # dosen: "anak-anak tiba-tiba hilang" -> figuran tetap ada sepanjang S2, lalu di S3 memudar bersama latar taman saat ganti ke kelas
    add_layer("Scene_2", "BG", "Teman_Taman", [frame(0, data["scenes"]["Scene_2"]["durasi"], *school_friends)])
    s3 = data["scenes"]["Scene_3"]
    bg3 = next(l for l in s3["layers"] if l["nama"] == "BG")["frames"]
    kelas = next(k for k in bg3 if any(e["n"] == "BG_Kelas.svg" for e in k["el"]))
    balik = next(k["i"] for k in bg3 if k["i"] > kelas["i"] and any(e["n"].startswith("BG_Taman_Sungai") for e in k["el"]))
    kelas = kelas["i"]
    pudar = lambda a: [{"n": n, "m": m, "p": [0, 0], "a": a} for n, m in school_friends]
    # taman -> pudar keluar saat ke kelas -> kosong -> pudar masuk saat kembali ke taman -> tetap sampai akhir S3
    add_layer("Scene_3", "BG", "Teman_Taman", [
        {"i": 0, "d": kelas, "tw": None, "ease": 0, "el": pudar(1)},
        {"i": kelas, "d": 14, "tw": "motion", "ease": 0, "el": pudar(1)},  # 14 frame = pudar latar lama (fla.tsx PUDAR)
        {"i": kelas + 14, "d": 1, "tw": None, "ease": 0, "el": pudar(0)},
        {"i": kelas + 15, "d": balik - kelas - 15, "tw": None, "ease": 0, "el": []},
        {"i": balik, "d": 14, "tw": "motion", "ease": 0, "el": pudar(0)},
        {"i": balik + 14, "d": s3["durasi"] - balik - 14, "tw": None, "ease": 0, "el": pudar(1)}])

    paddler, ukuran = buat_pendayung()
    data["ukuran"][paddler] = ukuran
    sk = 0.85  # orang dewasa: lebih tinggi dari anak-anak, tapi tidak raksasa (0.98 terlihat seperti anak besar)
    for scene_name in ("Scene_5", "Scene_6"):
        scene = data["scenes"][scene_name]
        boat = next(layer for layer in scene["layers"] if layer["nama"] == "Perahu")
        frames = []
        for key in boat["frames"]:
            if not key["el"]:
                frames.append({"i": key["i"], "d": key["d"], "tw": None, "ease": 0, "el": []})
                continue
            _, _, _, _, bx, by = key["el"][0]["m"]
            # di antara Raka & Dika; kaki & pusat tetap di tempat lama (skala 0.98), hanya tubuh yang mengecil
            x, y = bx + (83 if scene_name == "Scene_5" else 101) + (0.98 - sk) * 160, by - 80 + 0.98 * 266 - sk * 680
            # ikut tween & easing perahu supaya tidak meloncat antar keyframe
            frames.append({"i": key["i"], "d": key["d"], "tw": key["tw"], "ease": key["ease"],
                           "el": [{"n": paddler, "m": [sk, 0, 0, sk, x, y], "p": [0, 0]}]})
        # di bawah layer Perahu, Raka & Dika: berdiri di belakang anak-anak, pinggang ke bawah tertutup perahu
        layers = scene["layers"]
        bawah = max(i for i, l in enumerate(layers) if l["nama"] in ("Perahu", "Raka", "Dika"))
        layers.insert(bawah + 1, {"nama": "Pendayung", "tipe": "", "induk": None, "frames": frames})
    adegan_kamar(data)
    air_alami(data)
    suasana(data)
    suasana_luar(data)
    teras_dekat(data)
    sambung_s5_s6(data)
    squash_mendarat(data)
    garis_kejut(data)
    transisi_s7(data)
    kamar_dekor(data)
    kamar_hujan(data)
    beri_kanvas(data)
    for n in [n for n in data["ukuran"] if re.search(r"_(Tas|Piyama|Kasual|Pelampung|Teman)\.svg$", n)]:
        __import__("kedip").rapikan_mulut(n)  # sebelum varian 3/4 & kedip/mulut dibuat dari pose ini
    duduk_perahu(data)
    hadap(data)
    __import__("kedip").buat_kedip(data)  # varian mata tertutup; jadwal kedip di hidup()
    assert sum(s["durasi"] for s in data["scenes"].values()) == 5040
    (ROOT / "src/fla_revisi.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
