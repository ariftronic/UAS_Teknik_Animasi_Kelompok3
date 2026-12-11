"""Bentuk mulut per frame (24 fps) untuk tiap VO dari waktu kata (tools/kata_vo.json) + keras-pelan (tools/amplitudo_vo.json):
vokal tiap suku kata -> "A" "I" "U" "E" "O", jeda/suara pelan -> "" (tertutup). Hasil tools/mulut_vo.json, dipakai hidup() di src/fla.tsx.
Jalankan setelah kata_vo.py & amplitudo_vo.py:  python tools/mulut_vo.py
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANGKA = {"40": "empatpuluh"}


def vokal(kata):
    kata = ANGKA.get(kata, kata).lower()
    return [g[0].upper() for g in re.findall(r"[aiueo]+", kata)] or ["E"]


def jadwal(kata, amp):
    out = []
    for k, a in enumerate(amp):
        t, bentuk = (k + 0.5) / 24, ""
        for w, mulai, akhir in kata:
            if mulai <= t < akhir:
                v = vokal(w)
                bentuk = v[min(len(v) - 1, int((t - mulai) / max(akhir - mulai, 1e-3) * len(v)))]
                break
        out.append(bentuk if a >= 0.2 else "")
    return "".join(b or "-" for b in out)  # satu huruf per frame, "-" = tertutup


def lengkapi(kata, amp, teks):
    """Whisper kadang melewatkan sebagian kalimat (mis. awal kalimat Bu Lia): bila katanya lebih sedikit dari naskah,
    kata naskah dibagi sepanjang bagian bersuara sebanding jumlah hurufnya."""
    suara = [k for k, a in enumerate(amp) if a >= 0.2]
    kata_n = re.findall(r"[\w']+", teks)
    if not suara or len(kata) >= len(kata_n):
        return kata
    t0, t1, total = suara[0] / 24, (suara[-1] + 1) / 24, sum(len(w) for w in kata_n)
    out, t = [], t0
    for w in kata_n:
        d = (t1 - t0) * len(w) / total
        out.append([w, t, t + d])
        t += d
    return out


if __name__ == "__main__":
    kata = json.loads((ROOT / "tools/kata_vo.json").read_text(encoding="utf-8"))
    amp = json.loads((ROOT / "tools/amplitudo_vo.json").read_text(encoding="utf-8"))
    teks = {d["id"]: d["teks"] for d in json.loads((ROOT / "tools/dialog.json").read_text(encoding="utf-8"))}
    hasil = {i: jadwal(lengkapi(kata.get(i, []), a, teks.get(i[:5], "")), a) for i, a in amp.items()}
    assert vokal("Banjir") == ["A", "I"] and jadwal([["Lho", 0, 0.5]], [1] * 12) == "O" * 12
    (ROOT / "tools/mulut_vo.json").write_text(json.dumps(hasil, indent=0), encoding="utf-8")
    print("s4_01", hasil["s4_01"])
    print("s3_02", hasil["s3_02"])
