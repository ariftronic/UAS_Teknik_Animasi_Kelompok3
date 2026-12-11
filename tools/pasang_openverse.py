"""Ubah unduhan Openverse (folder argumen) jadi WAV 48 kHz stereo yang loudness-nya seragam -> public/musik, public/sfx.
SFX panjang dipotong ke jendela paling ramai + fade, supaya cues cukup menyebut nama file.
Jalankan: python tools/pasang_openverse.py <folder_unduhan>   (butuh ffmpeg di PATH)
"""
import subprocess, sys, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SR = 48000
# nama unduhan -> (folder tujuan, nama file, target LUFS, potong detik atau None)
PETA = {
    **{f"M0{i}": ("musik", f"ov_M0{i}", -18, None) for i in range(1, 10)},
    "dayung": ("sfx", "ov_dayung", -20, 2.5),
    "perahu": ("sfx", "ov_perahu", -20, 2.0),
    "karung": ("sfx", "ov_karung", -20, 1.5),
    "tepuk_anak": ("sfx", "ov_tepuk_anak", -20, 4.0),
    "sorak_anak": ("sfx", "ov_sorak_anak", -20, None),
    "pluk": ("sfx", "ov_pluk", -18, None),
    "rimshot": ("sfx", "ov_rimshot", -18, None),
}


def baca(p: Path, lufs: int) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11",
                          "-ar", str(SR), "-ac", "2", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").reshape(-1, 2).copy()


def potong(x: np.ndarray, dtk: float) -> np.ndarray:
    n = int(dtk * SR)
    if len(x) <= n:
        return x
    e = np.convolve((x ** 2).mean(1), np.ones(n), "valid")  # energi tiap jendela
    i = int(e[:: SR // 20].argmax()) * (SR // 20)
    y = x[i: i + n].copy()
    f = int(0.03 * SR)
    y[:f] *= np.linspace(0, 1, f)[:, None]
    y[-4 * f:] *= np.linspace(1, 0, 4 * f)[:, None]
    return y


def main(src: Path):
    for nama, (folder, keluar, lufs, dtk) in PETA.items():
        p = next(src.glob(nama + ".*"))
        x = baca(p, lufs)
        if dtk:
            x = potong(x, dtk)
        x = np.clip(x, -1, 1)
        q = ROOT / "public" / folder / f"{keluar}.wav"
        with wave.open(str(q), "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((x * 32767).astype("<i2").tobytes())
        print(q.name, round(len(x) / SR, 2), "dtk")
    assert len(list((ROOT / "public" / "musik").glob("ov_M0*.wav"))) == 9


if __name__ == "__main__":
    main(Path(sys.argv[1]))
