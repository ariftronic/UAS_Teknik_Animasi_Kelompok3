"""Suara anak (Raka, Dika, "Horeee!") dengan ElevenLabs, menggantikan edge-tts.
Key dibaca dari env ELEVENLABS_API_KEY atau .env proyek, tidak pernah dicetak.

  PYTHONUTF8=1 python tools/buat_vo_eleven.py --cari          # daftar suara anak di Voice Library
  PYTHONUTF8=1 python tools/buat_vo_eleven.py                 # olah MP3 di masuk_eleven/ (unduhan manual)
  PYTHONUTF8=1 python tools/buat_vo_eleven.py --api           # sisanya lewat API (paket berbayar)

Durasi tiap baris dijaga <= 110% durasi edge-tts lama (dipercepat atempo bila perlu), jadi cues.ts & total 5040 frame tetap.
File lama disalin dulu ke public/vo_edge/.
"""
import json, os, shutil, subprocess, sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
VO, CADANGAN, MENTAH = ROOT / "public/vo", ROOT / "public/vo_edge", ROOT / "masuk_eleven"  # MP3 unduhan manual dari elevenlabs.io (naskah: out/naskah_suara_anak.txt)
PILIHAN = ROOT / "tools/suara_eleven.json"  # {"Raka": "<voice_id>", "Dika": "<voice_id>", "Anak2": "<voice_id>"}
API = "https://api.elevenlabs.io/v1"


def kunci():
    k = os.environ.get("ELEVENLABS_API_KEY")
    env = ROOT / ".env"
    if not k and env.exists():
        for baris in env.read_text(encoding="utf-8-sig").splitlines():
            if baris.startswith("ELEVENLABS_API_KEY="):
                k = baris.split("=", 1)[1].strip().strip('"')
    if not k or "ISI_KEY" in k:
        sys.exit("ELEVENLABS_API_KEY belum ada di .env")
    return {"xi-api-key": k}


def cari(h):
    lihat = {}
    for kata in ("child", "kid", "boy"):
        r = requests.get(f"{API}/shared-voices", headers=h, params={"search": kata, "page_size": 30}, timeout=30)
        r.raise_for_status()
        for v in r.json()["voices"]:
            lihat[v["voice_id"]] = v
    for v in lihat.values():
        print(v["voice_id"], v.get("public_owner_id"), "|", v["name"], "|", v.get("gender"), v.get("age"),
              v.get("language"), "|", (v.get("description") or "")[:90], "|", v.get("preview_url"))


def pastikan_di_library(h, voice_id):
    """Suara Voice Library harus ditambahkan ke My Voices sebelum dipakai TTS."""
    if requests.get(f"{API}/voices/{voice_id}", headers=h, timeout=30).ok:
        return voice_id
    r = requests.get(f"{API}/shared-voices", headers=h, params={"search": voice_id}, timeout=30)
    r.raise_for_status()
    v = next(x for x in r.json()["voices"] if x["voice_id"] == voice_id)
    r = requests.post(f"{API}/voices/add/{v['public_owner_id']}/{voice_id}", headers=h, json={"new_name": v["name"]}, timeout=30)
    r.raise_for_status()
    return r.json()["voice_id"]


def tts(h, voice_id, teks, path):
    if path.exists() and path.stat().st_size and "--ulang" not in sys.argv:
        return
    r = requests.post(f"{API}/text-to-speech/{voice_id}", headers=h, timeout=120,
                      params={"output_format": "mp3_44100_128"},
                      json={"text": teks, "model_id": "eleven_multilingual_v2", "language_code": "id",
                            "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.35, "use_speaker_boost": True}})
    if r.status_code == 400 and "language_code" in r.text:  # model lama menolak language_code
        r = requests.post(f"{API}/text-to-speech/{voice_id}", headers=h, timeout=120, params={"output_format": "mp3_44100_128"},
                          json={"text": teks, "model_id": "eleven_multilingual_v2"})
    r.raise_for_status()
    path.write_bytes(r.content)


def detik(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out)


def pas(src, dst, batas):
    """Potong hening tepi, lalu percepat (maks 1,25x) bila lebih panjang dari slot; tulis MP3 ke public/vo."""
    tmp = src.with_suffix(".trim.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.12",
                    str(tmp)], check=True)
    t = detik(tmp)
    cepat = min(1.25, t / batas) if t > batas else 1.0
    log = subprocess.run(["ffmpeg", "-i", str(tmp), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    keras = float(log.rsplit("I:", 1)[1].split("LUFS")[0])  # samakan dengan VO edge-tts lama (~-17,5 LUFS) agar imbang dgn musik
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-af",
                    f"atempo={cepat:.4f},volume={-17.5 - keras:.2f}dB,alimiter=limit=0.95:level=disabled", "-ar", "24000", "-ac", "1",
                    "-b:a", "48k", str(dst)], check=True)
    return round(detik(dst), 3), cepat


def celah(semua):
    """Celah sepi (>= 0,12 s, 30 dB di bawah suara) sebagai kandidat titik potong: (tengah, lama) dalam detik."""
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(semua), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(pcm, dtype=np.float32)
    db = 20 * np.log10(np.sqrt((x[: len(x) // 160 * 160].reshape(-1, 160) ** 2).mean(1)) + 1e-9)  # per 10 ms
    sepi = db < np.percentile(db, 90) - 30
    hasil, s = [], None
    for i, v in enumerate(np.append(sepi, False)):
        if v and s is None:
            s = i
        elif not v and s is not None:
            if i - s >= 12 and s > 0 and i < len(sepi):
                hasil.append(((s + i) / 200, (i - s) / 100))
            s = None
    return hasil


def batas_whisper(kata, teks):
    """Cocokkan kata Whisper (tools/whisper_waktu.py) ke naskah; batas baris = tengah jeda antara kata terakhir baris i
    dan kata pertama baris i+1. Pengenalan yang meleset ('Rat' untuk 'Rak') ditangani blok replace difflib."""
    import difflib, re
    norm = lambda s: re.sub(r"[^0-9a-z]", "", s.lower())
    harap = [(i, norm(w)) for i, t in enumerate(teks) for w in re.split(r"[\s-]+", t) if norm(w)]
    dengar = [norm(k["w"]) for k in kata]
    baris = [None] * len(kata)
    for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, [w for _, w in harap], dengar, autojunk=False).get_opcodes():
        for j in range(b1, b2):  # kata dengar -> baris naskah (proporsional di blok replace/insert)
            src = a1 + (j - b1) * (a2 - a1) // max(1, b2 - b1) if a2 > a1 else max(0, a1 - 1)
            baris[j] = harap[min(src, len(harap) - 1)][0]
    for j in range(1, len(baris)):  # urutan baris tidak boleh mundur
        baris[j] = max(baris[j], baris[j - 1])
    cut = []
    for i in range(len(teks) - 1):
        akhir = max((j for j, b in enumerate(baris) if b <= i), default=None)
        mulai = min((j for j, b in enumerate(baris) if b > i), default=None)
        if akhir is None or mulai is None or mulai != akhir + 1:
            return None
        cut.append((kata[akhir]["b"], kata[mulai]["a"]))
    return cut


def pecah(semua, ids, harap, teks=None):
    """ElevenLabs tidak memberi jeda <break> penuh, jadi celah antarkalimat ~ celah di dalam kalimat.
    Pilih len(ids)-1 celah (DP) yang membuat panjang tiap potongan paling sebanding dengan durasi harapan."""
    kand, total = celah(semua), detik(semua)
    titik = [0.0] + [t for t, _ in kand] + [total]
    lama = [0.0] + [d for _, d in kand] + [0.0]
    k = total / sum(harap)
    n, m = len(ids), len(titik)
    inf = float("inf")
    biaya = [[inf] * m for _ in range(n + 1)]
    asal = [[0] * m for _ in range(n + 1)]
    biaya[0][0] = 0.0
    for j in range(1, n + 1):
        for b in range(1, m):
            for a in range(b):
                if biaya[j - 1][a] == inf:
                    continue
                c = biaya[j - 1][a] + ((titik[b] - titik[a]) - k * harap[j - 1]) ** 2 / (k * harap[j - 1]) - 0.8 * lama[b]
                if c < biaya[j][b]:
                    biaya[j][b], asal[j][b] = c, a
    batas, b = [m - 1], m - 1
    for j in range(n, 0, -1):
        b = asal[j][b]
        batas.append(b)
    batas = [titik[i] for i in reversed(batas)]
    waktu = semua.with_name(semua.name.replace("_semua.mp3", "_kata.json"))
    if teks and waktu.exists():  # Whisper ada: batas pasti dari kata, dirapatkan ke celah tersepi di jeda itu
        cut = batas_whisper(json.loads(waktu.read_text(encoding="utf-8")), teks)
        if cut is None:
            sys.exit(f"{semua.name}: kata Whisper tidak bisa dicocokkan ke naskah")
        pilih = []
        for a, b in cut:
            dalam = [(t, d) for t, d in kand if a - 0.05 <= t <= b + 0.05]
            pilih.append(max(dalam, key=lambda c: c[1])[0] if dalam else (a + b) / 2)
        batas = [0.0] + pilih + [total]
    for id_, a, b, h in zip(ids, batas, batas[1:], harap):
        print(f"  potong {id_}: {a:6.2f}-{b:6.2f}  {b - a:.2f}s (harapan {k * h:.2f}s)")
    for id_, a, b in zip(ids, batas, batas[1:]):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(semua), "-ss", f"{a:.3f}", "-to", f"{b:.3f}",
                        "-c:a", "libmp3lame", "-q:a", "2", str(MENTAH / f"{id_}.mp3")], check=True)


def main():
    if "--cari" in sys.argv:
        return cari(kunci())
    dialog = json.loads((ROOT / "tools/dialog.json").read_text(encoding="utf-8"))
    durasi = json.loads((ROOT / "tools/durasi_vo.json").read_text(encoding="utf-8"))
    if not CADANGAN.exists():
        shutil.copytree(VO, CADANGAN)  # suara edge-tts lama tetap ada untuk dibandingkan/dikembalikan
    MENTAH.mkdir(parents=True, exist_ok=True)
    kerja = []
    for d in dialog:
        if d["tokoh"] in ("Raka", "Dika"):
            kerja.append((d["id"], d["tokoh"], d["teks"]))
        elif d["tokoh"] == "Anak-anak":  # dua anak bersorak, ditumpuk di Remotion
            kerja += [(d["id"], "Raka", d["teks"]), (d["id"] + "b", "Dika", d["teks"])]
        elif (MENTAH / f"{d['id']}.mp3").exists():  # dewasa: hanya baris yang sudah diunduh (out/naskah_suara_dewasa.txt), sisanya tetap edge-tts
            kerja.append((d["id"], d["tokoh"], d["teks"]))
    for tokoh in ("Raka", "Dika"):  # satu MP3 berisi semua baris tokoh (dipisah <break time="1.5s" />) -> per baris
        semua = MENTAH / f"{tokoh.lower()}_semua.mp3"
        if semua.exists():
            ids = [k[0] for k in kerja if k[1] == tokoh]
            teks = {d["id"]: d["teks"] for d in dialog}
            pecah(semua, ids, [detik((CADANGAN if CADANGAN.exists() else VO) / f"{i}.mp3") for i in ids],
                  [teks[i[:5]] for i in ids])
    kurang = [k for k in kerja if not (MENTAH / f"{k[0]}.mp3").exists()]
    if kurang and "--api" not in sys.argv:
        sys.exit(f"Belum ada di {MENTAH.name}/: " + ", ".join(k[0] + ".mp3" for k in kurang))
    if kurang:  # --api: buat yang kurang lewat API (butuh paket berbayar & tools/suara_eleven.json)
        h = kunci()
        suara = {t: pastikan_di_library(h, v) for t, v in json.loads(PILIHAN.read_text(encoding="utf-8")).items()}
    for id_, tokoh, teks in kerja:
        mentah = MENTAH / f"{id_}.mp3"
        if not mentah.exists():
            tts(h, suara[tokoh], teks, mentah)
        lama = detik(CADANGAN / f"{id_}.mp3") if (CADANGAN / f"{id_}.mp3").exists() else 99  # baris baru (mis. s5_04): tanpa batas edge-tts
        durasi[id_], cepat = pas(mentah, VO / f"{id_}.mp3", lama * 1.10)
        print(f"{id_}: {lama:.2f}s -> {durasi[id_]:.2f}s" + (f" (dipercepat {cepat:.2f}x)" if cepat > 1 else ""))
    (ROOT / "tools/durasi_vo.json").write_text(json.dumps(durasi, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
