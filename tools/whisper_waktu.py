"""Timestamp per kata untuk masuk_eleven/<tokoh>_semua.mp3 -> masuk_eleven/<tokoh>_kata.json (dipakai buat_vo_eleven.pecah).
Jalankan dengan venv Whisper di D: (C: penuh), model juga di D::
  set HF_HOME=D:\\remotion-tmp\\hf & D:\\remotion-tmp\\whisper\\Scripts\\python tools\\whisper_waktu.py
"""
import json, subprocess

import numpy as np
from pathlib import Path

from faster_whisper import WhisperModel

MASUK = Path(__file__).resolve().parent.parent / "masuk_eleven"
model = WhisperModel("small", device="cpu", compute_type="int8")
for semua in sorted(MASUK.glob("*_semua.mp3")):
    # decode lewat ffmpeg: PyAV versi terpasang tidak cocok dengan faster-whisper 1.2.1
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(semua), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    segmen, _ = model.transcribe(np.frombuffer(pcm, dtype=np.float32), language="id", word_timestamps=True, vad_filter=False, beam_size=5)
    kata = [{"w": w.word.strip(), "a": round(w.start, 3), "b": round(w.end, 3)} for s in segmen for w in s.words]
    (MASUK / semua.name.replace("_semua.mp3", "_kata.json")).write_text(json.dumps(kata, ensure_ascii=False, indent=0), encoding="utf-8")
    print(semua.name, len(kata), "kata:", " ".join(k["w"] for k in kata))
