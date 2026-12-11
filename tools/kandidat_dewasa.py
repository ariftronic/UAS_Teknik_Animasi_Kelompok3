"""Kandidat suara dewasa (Pak Ivan, Bu Lia, Ibu, Relawan): beberapa suara bawaan x model (v2, v3 dengan tag emosi) x take.
Hasil D:/remotion-tmp/kandidat/<id>__<suara>__<model>_<take>.mp3; dinilai oleh nilai_kandidat.py (venv Whisper).
python tools/kandidat_dewasa.py
"""
import json, sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
from buat_vo_eleven import API, kunci

KELUAR = Path("D:/remotion-tmp/kandidat_id")
SUARA = {  # penutur asli Indonesia dari Voice Library (butuh paket berbayar, mis. Starter)
    "Pak Ivan": {"Rudi": "eNhgT85TrqoNsbRMRksy", "Bayu": "k5zOcoqhg7yq43AJTw1O", "Fajar": "RMwK8ThMVBJ6qopVD8K9", "Pateng": "BPLiKRicpachCKpnyORO"},
    "Bu Lia": {"Indah": "FKy1UQpGbmrrlfazcV3C", "Lestari": "XYSN383rIiQHtuCXGoa5", "Nara": "kpuGiOkiaFKT5KG9iFbD", "Serena": "fpsPI3vlnQ0anCTPiHk5"},
    "Ibu": {"Sekar": "33CcLXrtC3da6JgG9rLB", "Ningsih": "bJDJ2culDF5curzpPboT", "Melati": "wwJyGJhlbQfNmPt9DbbT", "Maya": "U3dExJoUNcmTY5H6GMuG"},
    "Relawan": {"Hendra": "NaeQoy7oTZIAiXszqRMM", "Tigor": "sxYRUJ3RFLJ2dEsIEqsa", "Teguh": "9w2xO257bzZSwTn0iI2Y", "Bambang": "j7n5yC6BN3oA2ZIWImty"},
}
EMOSI = {"s1_01": "[excited]", "s7_02": "[confused]", "s7_04": "[sheepish]", "s7_06": "[embarrassed laugh]",
         "s3_02": "[calm, gentle]", "s4_01": "[panicked, shouting]", "s4_03": "[exasperated]", "s5_04": "[warm, calling out]"}


def tts(h, voice, teks, model, path):
    if path.exists():
        return
    body = {"text": teks, "model_id": model, "language_code": "id"}
    if model == "eleven_multilingual_v2":
        body["voice_settings"] = {"stability": 0.45, "similarity_boost": 0.8, "style": 0.35, "use_speaker_boost": True}
    r = requests.post(f"{API}/text-to-speech/{voice}", headers=h, params={"output_format": "mp3_44100_128"}, json=body, timeout=120)
    r.raise_for_status()
    path.write_bytes(r.content)


if __name__ == "__main__":
    h = kunci()
    KELUAR.mkdir(parents=True, exist_ok=True)
    dialog = json.loads((Path(__file__).parent / "dialog.json").read_text(encoding="utf-8"))
    for d in dialog:
        for nama, vid in SUARA.get(d["tokoh"], {}).items():
            tts(h, vid, d["teks"], "eleven_multilingual_v2", KELUAR / f"{d['id']}__{nama}__v2_0.mp3")
            for k in range(2):
                tts(h, vid, f"{EMOSI[d['id']]} {d['teks']}", "eleven_v3", KELUAR / f"{d['id']}__{nama}__v3_{k}.mp3")
        print(d["id"], "ok")
