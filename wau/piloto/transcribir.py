"""Transcribe un video fuente palabra por palabra para elegir los cortes.

Uso: python3 transcribir.py <codigo> [prompt]
Deja <TMP>/fuente/<codigo>.json y muestra frases con el segundo de cada palabra inicial.
"""
import json, os, subprocess, sys
import numpy as np

SRC = os.environ.get("WAU_SRC", "/tmp/claude-0/s/113425466651/scratchpad/dic/proxy")
TMP = os.environ.get("WAU_TMP", "/tmp/claude-0/s/113425466651/scratchpad/build")
cod = sys.argv[1]
out = f"{TMP}/fuente/{cod}.json"
os.makedirs(os.path.dirname(out), exist_ok=True)
if not os.path.exists(out):
    from faster_whisper import WhisperModel
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{SRC}/{cod}.mp4", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True).stdout
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(np.frombuffer(raw, dtype=np.float32), language="es", word_timestamps=True,
                               initial_prompt=sys.argv[2] if len(sys.argv) > 2 else "")
    words = [{"t0": round(w.start, 2), "t1": round(w.end, 2), "w": w.word.strip()} for s in segs for w in s.words]
    json.dump(words, open(out, "w"), ensure_ascii=False)
words = json.load(open(out))
line, t0 = [], None
for i, w in enumerate(words):
    if not line:
        t0 = w["t0"]
    line.append(w["w"])
    gap = words[i + 1]["t0"] - w["t1"] if i + 1 < len(words) else 9
    if w["w"][-1:] in ".?!" or gap > 0.7 or len(line) > 14:
        print(f"{t0:7.2f}-{w['t1']:7.2f} {' '.join(line)}" + ("   [pausa %.1f]" % gap if gap > 0.7 and gap < 9 else ""))
        line = []
