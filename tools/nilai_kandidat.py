"""Nilai kandidat suara dewasa (D:/remotion-tmp/kandidat): kemiripan transkrip Whisper dengan naskah (1 - CER) dan
peluang bahasa Indonesia. Pilih satu suara per tokoh (rata-rata terbaik), lalu take terbaik per baris -> salin ke
masuk_eleven/<id>.mp3 dan tulis tools/pilihan_dewasa.json.  Venv Whisper:  D:/remotion-tmp/whisper/Scripts/python tools/nilai_kandidat.py
"""
import difflib, json, re, shutil, subprocess
from collections import defaultdict
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

ROOT = Path(__file__).resolve().parent.parent
KANDIDAT = Path("D:/remotion-tmp/kandidat_id")
dialog = {d["id"]: d for d in json.loads((ROOT / "tools/dialog.json").read_text(encoding="utf-8"))}
bersih = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower().replace("three point", "tri poin"))
model = WhisperModel("small", device="cpu", compute_type="int8")

skor = {}
for f in sorted(KANDIDAT.glob("*__*__*.mp3")):
    id_, suara, take = f.stem.split("__")
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, dtype=np.float32)
    seg, info = model.transcribe(x, beam_size=2)  # tanpa paksa bahasa: logat asing menurunkan peluang "id"
    teks = " ".join(s.text for s in seg)
    mirip = difflib.SequenceMatcher(None, bersih(teks), bersih(dialog[id_]["teks"])).ratio()
    p_id = info.language_probability if info.language == "id" else 0.0
    dur = len(x) / 16000
    skor[f.name] = {"id": id_, "suara": suara, "take": take, "mirip": round(mirip, 3), "p_id": round(p_id, 3), "dur": round(dur, 2), "teks": teks.strip()}
    print(f.name, skor[f.name]["mirip"], skor[f.name]["p_id"], dur, "|", teks.strip())

nilai = lambda s: s["mirip"] * 0.6 + s["p_id"] * 0.4
pilihan = {}
per_tokoh = defaultdict(lambda: defaultdict(list))
for s in skor.values():
    per_tokoh[dialog[s["id"]]["tokoh"]][s["suara"]].append(s)
for tokoh, per_suara in per_tokoh.items():
    # suara terbaik = rata-rata take terbaik tiap baris
    def rata(lst):
        terbaik = {}
        for s in lst:
            if nilai(s) > nilai(terbaik.get(s["id"], {"mirip": -1, "p_id": 0})):
                terbaik[s["id"]] = s
        return sum(nilai(s) for s in terbaik.values()) / len(terbaik), terbaik
    hasil = {v: rata(l) for v, l in per_suara.items()}
    suara = max(hasil, key=lambda v: hasil[v][0])
    print(tokoh, {v: round(r[0], 3) for v, r in hasil.items()}, "->", suara)
    for id_, s in hasil[suara][1].items():
        nama = f"{id_}__{s['suara']}__{s['take']}.mp3"
        shutil.copy(KANDIDAT / nama, ROOT / "masuk_eleven" / f"{id_}.mp3")
        pilihan[id_] = skor[nama]
(ROOT / "tools/pilihan_dewasa.json").write_text(json.dumps({"pilihan": pilihan, "semua": skor}, ensure_ascii=False, indent=1), encoding="utf-8")
