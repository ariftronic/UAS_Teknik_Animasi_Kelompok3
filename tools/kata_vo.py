"""Waktu tiap kata untuk semua public/vo/*.mp3 -> tools/kata_vo.json {id: [[kata, mulai_detik, akhir_detik], ...]}.
Teks dari naskah (tools/dialog.json) bila jumlah kata cocok dengan Whisper, selain itu kata Whisper. Dipakai lip-sync vokal.
Jalankan dengan venv Whisper di D: (lihat whisper_waktu.py):  D:/remotion-tmp/whisper/Scripts/python tools/kata_vo.py
"""
import json, re, subprocess
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

ROOT = Path(__file__).resolve().parent.parent
teks = {d["id"]: d["teks"] for d in json.loads((ROOT / "tools/dialog.json").read_text(encoding="utf-8"))}
model = WhisperModel("small", device="cpu", compute_type="int8")
hasil = {}
for f in sorted((ROOT / "public/vo").glob("*.mp3")):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    seg, _ = model.transcribe(np.frombuffer(pcm, dtype=np.float32), language="id", word_timestamps=True, beam_size=5,
                              initial_prompt=teks.get(f.stem[:5]))
    kata = [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in seg for w in s.words]
    naskah = re.findall(r"[\w']+", teks.get(f.stem[:5], ""))
    if len(naskah) == len(kata):
        kata = [[n, a, b] for n, (_, a, b) in zip(naskah, kata)]
    hasil[f.stem] = kata
    print(f.stem, " ".join(k[0] for k in kata))
(ROOT / "tools/kata_vo.json").write_text(json.dumps(hasil, ensure_ascii=False), encoding="utf-8")
