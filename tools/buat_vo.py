"""Buat VO per baris dialog.json -> public/vo/<id>.mp3, lalu tulis tools/durasi_vo.json.
Jalankan: PYTHONUTF8=1 .venv/Scripts/python tools/buat_vo.py  (butuh internet)
"""
import json, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXE = ROOT / ".venv" / "Scripts" / "edge-tts.exe"
OUT = ROOT / "public" / "vo"
ARDI, GADIS = "id-ID-ArdiNeural", "id-ID-GadisNeural"
SUARA = {  # tokoh -> (voice, pitch, rate)
    "Raka": (ARDI, "+25Hz", "+10%"),
    "Dika": (ARDI, "+15Hz", "+0%"),
    "Pak Ivan": (ARDI, "-5Hz", "-5%"),
    "Bu Lia": (GADIS, "+0Hz", "+0%"),
    "Ibu": (GADIS, "+0Hz", "+0%"),  # ibu Raka, suara sama dengan Bu Lia
}
# "Horeee!" anak-anak = dua suara ditumpuk di Remotion (<id>.mp3 + <id>b.mp3)
ANAK = [(GADIS, "+30Hz", "+10%"), (ARDI, "+35Hz", "+10%")]


def tts(teks, voice, pitch, rate, path):
    if path.exists() and path.stat().st_size > 0 and "--ulang" not in sys.argv:
        return
    for coba in range(5):  # layanan kadang menutup koneksi sementara
        r = subprocess.run([str(EXE), f"--voice={voice}", f"--pitch={pitch}", f"--rate={rate}",
                            f"--text={teks}", f"--write-media={path}"])
        if r.returncode == 0 and path.stat().st_size > 0:
            return
        time.sleep(3 * (coba + 1))
    raise RuntimeError(f"edge-tts gagal: {path.name}")


def durasi(path):
    # shortcut: edge-tts memberi MP3 CBR 48 kbps, jadi durasi = bit / 48000; ganti ke ffprobe bila format berubah
    return round(path.stat().st_size * 8 / 48000, 3)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    dialog = json.loads((ROOT / "tools" / "dialog.json").read_text(encoding="utf8"))
    hasil = {}
    for d in dialog:
        p = OUT / f"{d['id']}.mp3"
        if d["tokoh"] == "Anak-anak":
            for i, (v, pi, r) in enumerate(ANAK):
                q = OUT / f"{d['id']}{'b' if i else ''}.mp3"
                tts(d["teks"], v, pi, r, q)
                hasil[q.stem] = durasi(q)
            continue
        v, pi, r = SUARA[d["tokoh"]]
        if d.get("catatan") == "lirih":
            r = "-20%"
        elif d["scene"] in (6, 7):  # dialog scene 6-7 lebih panjang dari slot FLA: percepat 10%
            r = f"{int(r.rstrip('%')) + 10:+d}%"
        tts(d["teks"], v, pi, r, p)
        hasil[d["id"]] = durasi(p)
        print(d["id"], hasil[d["id"]])
    (ROOT / "tools" / "durasi_vo.json").write_text(json.dumps(hasil, indent=1), encoding="utf8")
    assert len(hasil) == len(dialog) + 1, "jumlah file VO tidak cocok"


if __name__ == "__main__":
    main()
