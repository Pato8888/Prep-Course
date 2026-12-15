#!/usr/bin/env python3
"""Analiza videos del Drive de WAU: metadatos, 6 cuadros con su segundo y
transcripción con tiempos (faster-whisper). Uso:
  python3 analizar.py <codigo> <ruta_video> <salida_dir>
Escribe <salida_dir>/<codigo>.json y <salida_dir>/<codigo>.jpg (tira de 6 cuadros).
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

cod, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json",
                        "-show_format", "-show_streams", path],
                       capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    a = any(s.get("codec_type") == "audio" for s in d.get("streams", []))
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(sd["rotation"])
    rot = int(v.get("tags", {}).get("rotate", rot))
    w, h = v.get("width", 0), v.get("height", 0)
    if abs(rot) in (90, 270):
        w, h = h, w
    tags = d.get("format", {}).get("tags", {})
    return {
        "duracion": round(float(d.get("format", {}).get("duration", 0) or 0), 2),
        "ancho": w, "alto": h,
        "orientacion": "vertical" if h > w else ("horizontal" if w > h else "cuadrado"),
        "audio": a,
        "fecha": tags.get("creation_time", "")[:19],
        "ubicacion": tags.get("com.apple.quicktime.location.ISO6709", ""),
    }


meta = probe(src)
dur = meta["duracion"] or 0.1
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
tiles = []
for i in range(6):
    t = round(dur * (i + 0.5) / 6, 1)
    fr = f"/tmp/_wau_{cod}_{i}.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", src,
                    "-frames:v", "1", "-vf", "scale=-2:480", fr])
    if os.path.exists(fr):
        im = Image.open(fr).convert("RGB")
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, 130, 40], fill="black")
        dr.text((6, 4), f"{t}s", fill="#D4FC59", font=font)
        tiles.append(im)
        os.remove(fr)
if tiles:
    W = sum(t.width for t in tiles) + 10 * (len(tiles) - 1)
    H = max(t.height for t in tiles) + 50
    sheet = Image.new("RGB", (W, H), "#231F1F")
    x = 0
    for t in tiles:
        sheet.paste(t, (x, 50))
        x += t.width + 10
    ImageDraw.Draw(sheet).text((8, 8), f"{cod}  {dur}s", fill="#FFFBE8", font=font)
    sheet.save(f"{out}/{cod}.jpg", quality=80)

segs = []
if meta["audio"]:
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-map", "0:a:0", "-ac", "1",
                          "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout
    audio = np.frombuffer(raw, dtype=np.float32)
    if audio.size:
        from faster_whisper import WhisperModel
        model = WhisperModel("small", device="cpu", compute_type="int8")
        it, _ = model.transcribe(audio, language="es", vad_filter=True)
        segs = [{"ini": round(s.start, 1), "fin": round(s.end, 1), "texto": s.text.strip()} for s in it]
meta["transcripcion"] = segs
json.dump(meta, open(f"{out}/{cod}.json", "w"), ensure_ascii=False, indent=1)
print(cod, meta["duracion"], meta["orientacion"], len(segs), "segmentos")
