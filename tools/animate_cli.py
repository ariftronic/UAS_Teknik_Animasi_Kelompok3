"""Penghubung kecil ke Adobe Animate 2023: jalankan JSFL dan baca hasilnya di terminal.

  python tools/animate_cli.py eval "fl.getDocumentDOM().name"   # hasil satu ekspresi
  python tools/animate_cli.py run skrip.jsfl                     # skrip; panggil log(x) untuk mengirim baris balik
  python tools/animate_cli.py info                               # dokumen terbuka, scene, layer scene aktif
  python tools/animate_cli.py png 4 252 D:/hasil.png             # ekspor PNG scene 4 frame 252 dokumen aktif
  python tools/animate_cli.py selftest

Cara kerja: skrip dibungkus try/catch, dijalankan lewat Animate.exe, hasil ditulis ke file lalu dibaca kembali.
Animate tetap menanyakan "Open JSFL File" (pilih Run as command) dan "script running long" (Yes) — dialog keamanan
bawaan Animate, sengaja tidak dilewati. Keluar dengan kode 1 bila skrip melempar error atau waktu habis.
"""
import argparse, os, subprocess, sys, time, uuid
from pathlib import Path
from urllib.parse import quote

ANIMATE = os.environ.get("ANIMATE_EXE", r"C:\Program Files\Adobe\Adobe Animate 2023\Animate.exe")
KERJA = Path(os.environ.get("ANIMATE_CLI_DIR", r"D:\remotion-tmp\animate_cli"))


def uri(path):
    """Path Windows -> URI JSFL: C:\\a b\\c.png -> file:///C|/a%20b/c.png"""
    p = Path(path).resolve().as_posix()
    drive, rest = p.split(":", 1)
    return f"file:///{drive}|" + quote(rest)


def bungkus(kode, hasil):
    return ("var __log = [];\nfunction log(x) { __log.push(String(x)); }\n"
            f"try {{\n{kode}\n}} catch (e) {{ __log.push('ERROR ' + e); }}\n"
            f"FLfile.write({uri(hasil)!r}, __log.join('\\n') + '\\n__SELESAI__');\n")


def jalankan(kode, batas=600):
    KERJA.mkdir(parents=True, exist_ok=True)
    nama = uuid.uuid4().hex[:8]
    skrip, hasil = KERJA / f"cli_{nama}.jsfl", KERJA / f"cli_{nama}.txt"
    skrip.write_text(bungkus(kode, hasil), encoding="utf-8")
    subprocess.Popen([ANIMATE, str(skrip)])
    akhir = time.time() + batas
    while time.time() < akhir:
        if hasil.exists() and hasil.read_text(encoding="utf-8", errors="replace").endswith("__SELESAI__"):
            teks = hasil.read_text(encoding="utf-8", errors="replace")[:-len("__SELESAI__")].rstrip("\n")
            skrip.unlink(missing_ok=True)
            hasil.unlink(missing_ok=True)
            return teks
        time.sleep(1)
    raise TimeoutError(f"Animate tidak membalas dalam {batas} detik (dialog belum dijawab?). Skrip: {skrip}")


INFO = """
for (var d = 0; d < fl.documents.length; d++) log('dokumen ' + d + ': ' + fl.documents[d].name);
var doc = fl.getDocumentDOM();
if (doc) {
  log('aktif: ' + doc.name + ' ' + doc.width + 'x' + doc.height + ' @' + doc.frameRate + 'fps');
  for (var s = 0; s < doc.timelines.length; s++) log('scene ' + s + ': ' + doc.timelines[s].name + ' (' + doc.timelines[s].frameCount + ' frame)');
  var tl = doc.getTimeline();
  for (var l = 0; l < tl.layers.length; l++) log('  layer ' + l + ': ' + tl.layers[l].name + ' [' + tl.layers[l].layerType + ']');
}
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Jalankan JSFL di Adobe Animate 2023 dan tampilkan hasilnya.")
    ap.add_argument("--batas", type=int, default=600, help="detik menunggu balasan (default 600)")
    sub = ap.add_subparsers(dest="perintah", required=True)
    sub.add_parser("eval").add_argument("ekspresi")
    sub.add_parser("run").add_argument("skrip")
    sub.add_parser("info")
    p = sub.add_parser("png")
    p.add_argument("scene", type=int); p.add_argument("frame", type=int); p.add_argument("keluar")
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    if a.perintah == "selftest":
        assert uri(r"C:\a b\c.png") == "file:///C|/a%20b/c.png", uri(r"C:\a b\c.png")
        b = bungkus("log(1)", r"D:\x.txt")
        assert "FLfile.write('file:///D|/x.txt'" in b and "catch (e)" in b
        print("selftest ok")
        return 0
    kode = {"eval": lambda: f"log({a.ekspresi});",
            "run": lambda: Path(a.skrip).read_text(encoding="utf-8"),
            "info": lambda: INFO,
            "png": lambda: (f"var doc = fl.getDocumentDOM(); doc.editScene({a.scene}); doc.getTimeline().currentFrame = {a.frame};"
                            f"log(doc.exportPNG({uri(a.keluar)!r}, true, true));")}[a.perintah]()
    try:
        teks = jalankan(kode, a.batas)
    except TimeoutError as e:
        print(e, file=sys.stderr)
        return 1
    print(teks)
    return 1 if any(b.startswith("ERROR ") for b in teks.splitlines()) else 0


if __name__ == "__main__":
    sys.exit(main())
