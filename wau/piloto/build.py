"""Arma los reels de WAU desde specs.json.

Uso: python3 build.py specs.json [slug ...]
Pasos por reel: corta los tramos del video fuente, transcribe palabra por palabra,
dibuja el gancho, la leyenda y el CTA con la marca de WAU, quema subtítulos y
normaliza el audio a -14 LUFS. Deja una hoja de cuadros para revisar.
"""
import json, os, subprocess, sys, re
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
WAU = os.path.dirname(AQUI)
FUENTES = f"{WAU}/marca/fuentes"
LOGO = f"{WAU}/marca/WAU_imagotipo_lima.png"
SRC = os.environ.get("WAU_SRC", "/tmp/claude-0/s/113425466651/scratchpad/dic/proxy")
TMP = os.environ.get("WAU_TMP", "/tmp/claude-0/s/113425466651/scratchpad/build")
OUT = f"{AQUI}/render"
W, H, FPS = 1080, 1920, 30
NEGRO, LIMA, BLANCO = (35, 31, 31), (212, 252, 89), (255, 251, 232)
SAFE_X = 90  # margen lateral
F = {
    "sans": ImageFont.truetype(f"{FUENTES}/inter-tight-latin-800-normal.ttf", 74),
    "sans_s": ImageFont.truetype(f"{FUENTES}/inter-tight-latin-700-normal.ttf", 40),
    "serif": ImageFont.truetype(f"{FUENTES}/instrument-serif-latin-400-italic.ttf", 92),
}


def run(c):
    subprocess.run(c, check=True)


def caja(lines, fondo, color, pad=(44, 30), radio=36):
    """Rectángulo redondeado con líneas de texto (cada una con su fuente)."""
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    sizes = [d0.textbbox((0, 0), t, font=F[f], anchor="lt") for t, f in lines]
    gap = 10
    wmax = max(b[2] - b[0] for b in sizes)
    htot = sum(F[f].size * 1.08 for _, f in lines) + gap * (len(lines) - 1)
    bw, bh = int(wmax + 2 * pad[0]), int(htot + 2 * pad[1])
    assert bw <= W - 2 * SAFE_X, ("texto demasiado ancho", lines, bw)
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, bw - 1, bh - 1), radio, fill=fondo)
    y = pad[1]
    for (t, f), b in zip(lines, sizes):
        d.text((bw / 2, y + F[f].size * 0.54), t, font=F[f], fill=color, anchor="mm")
        y += F[f].size * 1.08 + gap
    return im


def capa(path, piezas):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for p, (x, y) in piezas:
        if x == "c":
            x = (W - p.width) // 2
        im.alpha_composite(p, (int(x), int(y)))
    im.save(path)
    return path


def logo(ancho, alfa=1.0):
    lg = Image.open(LOGO)
    lg = lg.crop(lg.getbbox())
    lg = lg.resize((ancho, round(ancho * lg.height / lg.width)), Image.LANCZOS)
    if alfa < 1:
        lg.putalpha(lg.split()[3].point(lambda v: int(v * alfa)))
    return lg


def silencios(cod, db=-35, d=0.45):
    cache = f"{TMP}/fuente/{cod}.sil{db}.json"
    if not os.path.exists(cache):
        r = subprocess.run(["ffmpeg", "-nostats", "-i", f"{SRC}/{cod}.mp4", "-vn", "-af",
                            f"silencedetect=noise={db}dB:d={d}", "-f", "null", "-"], capture_output=True, text=True).stderr
        ini = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
        fin = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
        json.dump(list(zip(ini, fin)), open(cache, "w"))
    return json.load(open(cache))


def apretar(segs, src_def, margen=0.15, db=-35):
    """Saca los silencios largos (medidos en el audio) dentro de cada tramo."""
    out = []
    for seg in segs:
        cod, a, b = seg if len(seg) == 3 else (src_def, *seg)
        cur = a
        for s0, s1 in silencios(cod, db):
            if s1 <= a or s0 >= b:
                continue
            c0, c1 = max(s0, a), min(s1, b)
            if c0 - cur > 0.25:
                out.append([cod, round(cur, 2), round(min(c0 + margen, b), 2)])
            cur = max(cur, c1 - margen)
        if b - cur > 0.25:
            out.append([cod, round(cur, 2), b])
    return out


def cortar(spec, T):
    """Corta cada tramo por separado (poca memoria) y los une."""
    partes = []
    for i, seg in enumerate(spec["segs"]):
        cod, a, b = seg if len(seg) == 3 else (spec["src"], *seg)
        src = f"{SRC}/{cod}.mp4"
        o = f"{T}/p{i:02d}.mp4"
        d = b - a
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-i", src, "-t", f"{d:.3f}",
             "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},format=yuv420p",
             "-af", f"afade=t=in:d=0.03,afade=t=out:st={d - 0.04:.2f}:d=0.04,aresample=48000",
             "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-c:a", "pcm_s16le", o])
        partes.append(o)
    open(f"{T}/lista.txt", "w").write("".join(f"file '{p}'\n" for p in partes))
    base = f"{T}/base.mkv"
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{T}/lista.txt", "-c", "copy", base])
    return base


def palabras(base, T, spec):
    cache = f"{T}/words.json"
    if os.path.exists(cache) and json.load(open(cache)).get("segs") == spec["segs"]:
        return json.load(open(cache))["words"]
    import numpy as np
    from faster_whisper import WhisperModel
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", base, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True).stdout
    audio = np.frombuffer(raw, dtype=np.float32)
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(audio, language="es", word_timestamps=True, vad_filter=False,
                               initial_prompt=spec.get("prompt", ""))
    words = [{"t0": round(w.start, 2), "t1": round(w.end, 2), "w": w.word.strip()} for s in segs for w in s.words]
    json.dump({"segs": spec["segs"], "words": words}, open(cache, "w"), ensure_ascii=False, indent=0)
    return words


def ts(t):
    h, r = divmod(max(t, 0), 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def subtitulos(words, spec, T, dur):
    fix = spec.get("fix", {})
    for t, nuevo in spec.get("fix_t", []):  # corrige la palabra que empieza en el segundo t del reel
        for w in words:
            if abs(w["t0"] - t) < 0.04:
                w["w"] = nuevo
    # une números partidos por whisper ("1" + ".200")
    j = []
    for w in words:
        if j and ((re.match(r"^[.,]\d", w["w"]) and re.match(r"^\d+$", j[-1]["w"])) or
                  (w["w"].startswith("%") and re.match(r"^\d+$", j[-1]["w"]))):
            j[-1] = {**j[-1], "w": j[-1]["w"] + w["w"].replace("%", " %", 1) if w["w"].startswith("%") else j[-1]["w"] + w["w"], "t1": w["t1"]}
        else:
            j.append(dict(w))
    words = j
    quitar = spec.get("quitar", [])  # tramos [a,b] con palabras que whisper inventó
    words = [w for w in words if not any(a <= w["t0"] < b for a, b in quitar)]
    for w in words:
        k = re.sub(r"[^\wáéíóúñü]", "", w["w"].lower())
        if k in fix:
            w["w"] = re.sub(re.escape(k), fix[k], w["w"], flags=re.I)
    grupos, g = [], []
    for w in words:
        g.append(w)
        txt = " ".join(x["w"] for x in g)
        if len(g) >= 3 or len(txt) >= 16 or w["w"][-1:] in ".,?!:":
            grupos.append(g)
            g = []
    if g:
        grupos.append(g)
    y = spec.get("subs_y", 1330)
    ass = f"""[Script Info]
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Inter Tight ExtraBold,78,&H00E8FBFF,&H0059FCD4,&H001F1F23,&H64000000,0,0,0,0,100,100,0,0,1,6,2,8,{SAFE_X},{SAFE_X},{y},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ocultar = spec.get("sin_subs", [])  # tramos [a,b] del reel donde no van subtítulos
    for i, g in enumerate(grupos):
        a = g[0]["t0"]
        b = grupos[i + 1][0]["t0"] if i + 1 < len(grupos) and grupos[i + 1][0]["t0"] - g[-1]["t1"] < 0.6 else g[-1]["t1"] + 0.25
        b = min(b, dur)
        if any(x0 <= a < x1 for x0, x1 in ocultar):
            continue
        txt = " ".join(x["w"] for x in g).rstrip(",")
        ass += f"Dialogue: 0,{ts(a)},{ts(b)},Sub,,0,0,0,,{txt}\n"
    open(f"{T}/subs.ass", "w").write(ass)
    open(f"{T}/texto.txt", "w").write("\n".join(f"{x[0]['t0']:6.2f} " + " ".join(w["w"] for w in x) for x in grupos))
    return f"{T}/subs.ass"


def build(spec):
    T = f"{TMP}/{spec['slug']}"
    os.makedirs(T, exist_ok=True)
    if spec.get("apretar"):
        spec["segs"] = apretar(spec["segs"], spec.get("src"))
    os.makedirs(OUT, exist_ok=True)
    base = cortar(spec, T)
    dur = sum(seg[-1] - seg[-2] for seg in spec["segs"])
    words = palabras(base, T, spec)
    ass = subtitulos(words, spec, T, dur)

    hk = spec["hook"]
    piezas = [(caja([(t, f) for t, f in hk["lines"]], LIMA + (255,), NEGRO), ("c", hk.get("y", 300)))]
    if spec.get("label"):
        piezas.append((caja([(spec["label"], "sans_s")], NEGRO + (215,), BLANCO, pad=(26, 14), radio=22),
                       ("c", hk.get("y", 300) - 90)))
    capa(f"{T}/hook.png", piezas)
    marca = [(logo(150, 0.85), (W - SAFE_X - 150, 235))]
    if spec.get("label"):
        marca.append((caja([(spec["label"], "sans_s")], NEGRO + (200,), BLANCO, pad=(22, 12), radio=20), (SAFE_X, 230)))
    capa(f"{T}/marca.png", marca)
    cta = spec["cta"]
    lineas = cta["text"] if isinstance(cta["text"], list) else [cta["text"]]
    capa(f"{T}/cta.png", [(caja([(t, "serif") for t in lineas], NEGRO + (235,), LIMA), ("c", cta.get("y", 300)))])

    t_hook = hk.get("t", 3.0)
    t_cta = max(t_hook, dur - cta.get("dur", 3.5))
    fc = (f"[0:v]subtitles={ass}:fontsdir={FUENTES}[s];"
          f"[s][1:v]overlay=0:0:enable='between(t,0,{t_hook})'[a1];"
          f"[a1][2:v]overlay=0:0:enable='between(t,{t_hook},{dur})'[a2];"
          f"[a2][3:v]overlay=0:0:enable='between(t,{t_cta},{dur})'[v];"
          f"[0:a]highpass=f=80,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3:attack=5:release=120[a]")
    tmp = f"{T}/tmp.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-i", base, "-i", f"{T}/hook.png", "-i", f"{T}/marca.png", "-i", f"{T}/cta.png",
         "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "19", "-preset", "medium",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", tmp])
    m = subprocess.run(["ffmpeg", "-nostats", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    d = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    P = (f"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:"
         f"measured_thresh={d['input_thresh']}:offset={d['target_offset']}")
    out = f"{OUT}/wau-piloto-{spec['slug']}.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:v", "copy", "-af",
         f"loudnorm=I=-14:TP=-1.5:LRA=11:{P}:linear=true", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", out])
    # hoja de cuadros: uno por segundo, para revisar caras y zona segura
    run(["ffmpeg", "-v", "error", "-y", "-i", out, "-vf", "fps=1,scale=216:384,tile=10x4:padding=4", "-frames:v", "1",
         f"{T}/cuadros.jpg"])
    print("ok", spec["slug"], round(dur, 1), "s ->", out)


if __name__ == "__main__":
    specs = json.load(open(sys.argv[1]))
    only = sys.argv[2:]
    for s in specs:
        if not only or s["slug"] in only:
            build(s)
