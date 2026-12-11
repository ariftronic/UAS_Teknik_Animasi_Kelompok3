"""Sintesis musik latar orisinal (M01–M09 di sheet Audio) + SFX yang belum ada -> public/musik, public/sfx.
Semua dibuat dari nol dengan numpy (tanpa sampel / lisensi pihak ketiga).
Jalankan: python tools/buat_musik.py
"""
import wave
from pathlib import Path
import numpy as np

SR = 44100
ROOT = Path(__file__).resolve().parent.parent
rng = np.random.default_rng(7)

NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(nama, okt):
    return 440.0 * 2 ** ((NOTE[nama] + 12 * (okt + 1) - 69) / 12)


def env(n, a=0.005, r=0.3):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / r)
    return e


def marimba(f, dur, vol=0.3):
    n = int(dur * SR); t = np.arange(n) / SR
    return vol * env(n, 0.002, 0.25) * (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.05))


def pluck(f, dur, vol=0.25):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.3 for k in range(1, 6))
    return vol * env(n, 0.002, 0.12) * s


def pad(fs, dur, vol=0.12):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * d * t) for f in fs for d in (0.997, 1.003))
    a = np.minimum(1, t / 0.4) * np.minimum(1, (dur - t) / 0.4).clip(0)
    return vol * a * s / len(fs)


def bass(f, dur, vol=0.35, r=0.35):
    n = int(dur * SR); t = np.arange(n) / SR
    return vol * env(n, 0.004, r) * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t))


def kick(vol=0.5):
    n = int(0.25 * SR); t = np.arange(n) / SR
    return vol * np.exp(-t / 0.08) * np.sin(2 * np.pi * (50 + 90 * np.exp(-t / 0.03)) * t)


def noise(dur, decay, vol, hp=True):
    n = int(dur * SR); x = rng.standard_normal(n)
    if hp:
        x = np.diff(x, prepend=0)  # high-pass kasar
    return vol * x * np.exp(-np.arange(n) / SR / decay)


def taruh(buf, sig, t):
    i = int(t * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i]


# Akor: (akar, okt, jenis)
def akor(akar, jenis="maj", okt=4):
    iv = {"maj": [0, 4, 7], "min": [0, 3, 7], "sus": [0, 5, 7], "dim": [0, 3, 6]}[jenis]
    base = NOTE[akar] + 12 * (okt + 1)
    return [440 * 2 ** ((base + i - 69) / 12) for i in iv]


def lagu(bpm, prog, bars_per_chord=1, ulang=2, gaya="ceria", vol=1.0):
    """prog: list (akar, jenis). Menghasilkan loop mulus (panjang = kelipatan bar)."""
    beat = 60 / bpm
    total = len(prog) * bars_per_chord * 4 * beat * ulang
    buf = np.zeros(int(total * SR) + SR)
    t = 0.0
    for u in range(ulang):
        for ci, (ak, jn) in enumerate(prog):
            fs = akor(ak, jn)
            dur = bars_per_chord * 4 * beat
            if gaya in ("ceria", "hangat", "reflektif", "penutup", "tegang"):
                taruh(buf, pad(fs, dur, 0.10 if gaya != "tegang" else 0.08), t)
            for b in range(bars_per_chord * 4):
                tb = t + b * beat
                root = akor(ak, jn, 2)[0]
                if gaya == "ceria":
                    taruh(buf, bass(root, beat * 0.9), tb)
                    for k, f in enumerate([fs[b % 3] * 2, fs[(b + 1) % 3] * 2]):
                        taruh(buf, marimba(f, beat, 0.18), tb + k * beat / 2)
                    if b % 2 == 0: taruh(buf, kick(0.35), tb)
                    else: taruh(buf, noise(0.15, 0.05, 0.12), tb)
                    taruh(buf, noise(0.05, 0.015, 0.05), tb + beat / 2)
                elif gaya == "komedi":  # oom-pah staccato + melodi lompat
                    taruh(buf, bass(root if b % 2 == 0 else root * 1.5, beat * 0.4, 0.4, 0.1), tb)
                    taruh(buf, pluck(fs[(b + 1) % 3] * 2, beat * 0.4, 0.14), tb + beat / 2)
                    if rng.random() < 0.6:
                        taruh(buf, pluck(fs[int(rng.integers(3))] * 4, beat * 0.3, 0.10), tb + beat * 0.75)
                    taruh(buf, noise(0.04, 0.01, 0.05), tb + beat / 2)
                elif gaya == "tegang":  # denyut bass 8-an + tik-tok
                    for h in range(2):
                        taruh(buf, bass(root, beat * 0.45, 0.3, 0.12), tb + h * beat / 2)
                    taruh(buf, pluck(fs[2] * 4 if b % 2 else fs[0] * 4, 0.12, 0.05), tb)
                elif gaya == "panik":  # cepat, kromatik naik, tetap lucu
                    for h in range(2):
                        f = root * 2 ** (((b * 2 + h) % 6) / 12)
                        taruh(buf, pluck(f * 2, beat * 0.4, 0.13), tb + h * beat / 2)
                    taruh(buf, kick(0.3) if b % 2 == 0 else noise(0.12, 0.04, 0.12), tb)
                    taruh(buf, noise(0.03, 0.01, 0.05), tb + beat / 2)
                elif gaya == "reflektif":
                    if b in (0, 2):
                        taruh(buf, marimba(fs[(b // 2 + ci) % 3] * 2, beat * 2, 0.12), tb)
                    if b == 0: taruh(buf, bass(root, beat * 3, 0.25, 1.2), tb)
                elif gaya == "hangat":
                    taruh(buf, bass(root, beat * 0.95, 0.28, 0.6), tb) if b % 2 == 0 else None
                    for k in range(2):
                        taruh(buf, marimba(fs[(b * 2 + k) % 3] * 2, beat, 0.12), tb + k * beat / 2)
                    if b % 2 == 1: taruh(buf, noise(0.1, 0.04, 0.06), tb)
                elif gaya == "penutup":
                    if b == 0:
                        taruh(buf, bass(root, beat * 4, 0.22, 2.0), tb)
                        for k, f in enumerate(fs):
                            taruh(buf, marimba(f * 2, beat * 3, 0.1), tb + k * beat / 3)
            t += dur
    buf = buf[: int(total * SR)]
    if gaya == "penutup":
        buf *= np.linspace(1, 0, len(buf)) ** 1.5  # resolusi lalu senyap
    return buf * vol


def simpan(nama, mono, folder):
    mono = mono / max(1e-9, np.abs(mono).max()) * 0.85
    # stereo lebar sedikit: kanan tertunda 6 ms
    d = int(0.006 * SR)
    st = np.stack([mono, np.concatenate([np.zeros(d), mono[:-d]])], axis=1)
    p = ROOT / "public" / folder / f"{nama}.wav"
    p.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())
    print(p.name, round(len(mono) / SR, 1), "dtk")


def sfx_tepuk(dur=3.0):
    buf = np.zeros(int(dur * SR))
    for _ in range(90):  # banyak tangan bertepuk acak
        taruh(buf, noise(0.06, 0.012, rng.uniform(0.2, 0.5)), rng.uniform(0, dur - 0.5))
    return buf * np.linspace(1, 0.2, len(buf))


def sfx_karung(dur=1.2):
    x = noise(dur, 0.5, 0.4) * (0.5 + 0.5 * np.abs(np.sin(np.linspace(0, 9, int(dur * SR)))))
    return x


def sfx_dayung(dur=1.4):
    n = int(dur * SR); x = rng.standard_normal(n)
    x = np.convolve(x, np.ones(30) / 30, "same")  # low-pass: suara air berat
    return x * np.exp(-np.arange(n) / SR / 0.35) * np.minimum(1, np.arange(n) / SR / 0.08)


def sfx_goyang(dur=1.6):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.convolve(rng.standard_normal(n), np.ones(60) / 60, "same")
    return x * (0.5 + 0.5 * np.sin(2 * np.pi * 1.6 * t)) * np.exp(-t / 0.9)


def main():
    I, IV, V, vi = ("C", "maj"), ("F", "maj"), ("G", "maj"), ("A", "min")
    simpan("M01_opening_ceria", lagu(120, [I, V, vi, IV], ulang=2, gaya="ceria"), "musik")
    simpan("M02_ringan_lucu", lagu(128, [("F", "maj"), ("C", "maj"), ("F", "maj"), ("C", "maj"), ("A#", "maj"), ("F", "maj"), ("C", "maj"), ("F", "maj")], ulang=2, gaya="komedi"), "musik")
    simpan("M03_komedi_cepat", lagu(150, [("G", "maj"), ("D", "maj"), ("G", "maj"), ("C", "maj"), ("D", "maj"), ("G", "maj")], ulang=3, gaya="komedi"), "musik")
    simpan("M04_sedikit_tegang", lagu(92, [("A", "min"), ("A", "min"), ("F", "maj"), ("E", "maj")], bars_per_chord=2, ulang=2, gaya="tegang"), "musik")
    simpan("M05_panik_komedi", lagu(160, [("D", "min"), ("D", "min"), ("A#", "maj"), ("A", "maj")], bars_per_chord=2, ulang=3, gaya="panik"), "musik")
    simpan("M06_reflektif", lagu(72, [("A", "min"), ("F", "maj"), ("C", "maj"), ("G", "maj")], ulang=3, gaya="reflektif"), "musik")
    simpan("M07_hangat_optimis", lagu(100, [("G", "maj"), ("D", "maj"), ("E", "min"), ("C", "maj")], ulang=3, gaya="hangat"), "musik")
    simpan("M08_ceria_optimis", lagu(124, [("D", "maj"), ("A", "maj"), ("B", "min"), ("G", "maj")], ulang=3, gaya="ceria"), "musik")
    simpan("M09_penutup", lagu(80, [("F", "maj"), ("G", "maj"), ("C", "maj")], ulang=1, gaya="penutup"), "musik")
    simpan("tepuk_tangan", sfx_tepuk(), "sfx")
    simpan("karung", sfx_karung(), "sfx")
    simpan("dayung", sfx_dayung(), "sfx")
    simpan("perahu_goyang", sfx_goyang(), "sfx")
    assert len(list((ROOT / "public" / "musik").glob("M0*.wav"))) == 9


if __name__ == "__main__":
    main()
