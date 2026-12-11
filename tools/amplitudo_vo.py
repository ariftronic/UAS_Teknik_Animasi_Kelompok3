"""Keras-pelan tiap public/vo/*.mp3 per frame (24 fps), 0..1 -> tools/amplitudo_vo.json (dipakai gerak bicara di OneForAll.tsx).
Jalankan setelah buat_vo_eleven.py / buat_vo.py: python tools/amplitudo_vo.py
"""
import json, subprocess
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
FPS, SR = 24, 24000


def amplitudo(path):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, dtype=np.float32)
    n = SR // FPS
    x = np.pad(x, (0, -len(x) % n))
    rms = np.sqrt((x.reshape(-1, n) ** 2).mean(axis=1))
    a = np.clip(rms / (np.percentile(rms, 90) + 1e-9), 0, 1)
    out, v = [], 0.0
    for t in a:  # serang cepat, lepas pelan: tidak bergetar tiap frame
        v = t if t > v else v + (t - v) * 0.45
        out.append(round(float(v), 2))
    return out


if __name__ == "__main__":
    hasil = {p.stem: amplitudo(p) for p in sorted((ROOT / "public/vo").glob("*.mp3"))}
    assert hasil and all(0 <= v <= 1 for a in hasil.values() for v in a)
    (ROOT / "tools/amplitudo_vo.json").write_text(json.dumps(hasil, separators=(",", ":")), encoding="utf-8")
    print(len(hasil), "file;", "s6_03:", hasil.get("s6_03"))
