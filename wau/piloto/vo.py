"""Reels con voz en off (ElevenLabs) para WAU: 09-colador (animado) y 10-primera-reunion (tomas reales).

Uso: python3 vo.py [09-colador] [10-primera-reunion]
La voz está en $WAU_VO/r09.mp3 y r10.mp3. Los tiempos de cada palabra salen de whisper y se
alinean contra el guion exacto, así los subtítulos dicen lo mismo que el guion.
"""
import difflib, json, math, os, re, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
import build as B

VO = os.environ.get("WAU_VO", "/tmp/claude-0/s/113425466651/scratchpad/vo")
RAW = os.environ.get("WAU_RAW", "/tmp/claude-0/s/113425466651/scratchpad/raw")
W, H, FPS = B.W, B.H, B.FPS
NEGRO, LIMA, BLANCO = B.NEGRO, B.LIMA, B.BLANCO
GRIS = (90, 84, 84)
CREMA = (249, 197, 172)

GUION = {
    "09-colador": ("r09.mp3", "Tu embudo de ventas no es un embudo. Es un colador. Por cada cien consultas que entran, ¿cuántas llegan a presupuesto? ¿Y cuántos de esos presupuestos se cierran? Si no sabés el número de cada etapa, no sabés por dónde se te escapa la plata. Hacé esto el lunes: dibujá las etapas de tu proceso comercial y anotá qué porcentaje pasa de una a la otra. Si no sabés ese porcentaje, ahí tenés tu primera alerta. Dejá de decir \"no estamos vendiendo\". Empezá a decir: \"estamos perdiendo ventas acá\"."),
    "10-primera-reunion": ("r10.mp3", "¿Qué pasa en la primera reunión con WAU? No llegamos con una receta. Antes de proponer cualquier solución, necesitamos entender tres cosas. Uno: cómo funciona realmente tu negocio. Dos: dónde se generan los cuellos de botella. Tres: qué oportunidades todavía no estás aprovechando. Por eso en WAU no trabajamos con recetas ni proyectos enlatados. Cada empresa necesita una estrategia construida sobre su propia realidad."),
}


def fnt(nombre, size):
    return ImageFont.truetype(f"{B.FUENTES}/{nombre}", size)


SANS = lambda s: fnt("inter-tight-latin-800-normal.ttf", s)
SANS7 = lambda s: fnt("inter-tight-latin-700-normal.ttf", s)
SERIF = lambda s: fnt("instrument-serif-latin-400-italic.ttf", s)


def norm(w):
    return re.sub(r"[^\wáéíóúñü]", "", w.lower())


def palabras(slug):
    mp3, texto = GUION[slug]
    T = f"{B.TMP}/{slug}"
    os.makedirs(T, exist_ok=True)
    cache = f"{T}/words.json"
    if os.path.exists(cache):
        return json.load(open(cache))
    import numpy as np
    from faster_whisper import WhisperModel
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{VO}/{mp3}", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True).stdout
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(np.frombuffer(raw, dtype=np.float32), language="es", word_timestamps=True)
    wh = [(w.start, w.end, w.word.strip()) for s in segs for w in s.words]
    guion = texto.split()
    sm = difflib.SequenceMatcher(a=[norm(x) for x in guion], b=[norm(w[2]) for w in wh], autojunk=False)
    t = [None] * len(guion)
    for op, a0, a1, b0, b1 in sm.get_opcodes():
        if op == "equal":
            for k in range(a1 - a0):
                t[a0 + k] = wh[b0 + k][:2]
        elif b1 > b0:  # reparte el tramo distinto en partes iguales
            s0, s1 = wh[b0][0], wh[b1 - 1][1]
            n = a1 - a0
            for k in range(n):
                t[a0 + k] = (s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n)
    for i in range(len(t)):  # palabras sin tiempo: entre la anterior y la siguiente
        if t[i] is None:
            p = t[i - 1][1] if i else 0
            t[i] = (p, p + 0.2)
    words = [{"t0": round(a, 2), "t1": round(b, 2), "w": g} for (a, b), g in zip(t, guion)]
    json.dump(words, open(cache, "w"), ensure_ascii=False, indent=0)
    return words


def dur_audio(slug):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 f"{VO}/{GUION[slug][0]}"], capture_output=True, text=True).stdout)


def ease(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 3


# ---------- 09 colador: animación con la marca ----------

def texto_c(d, y, t, f, color, alfa=1.0):
    d.text((W / 2, y), t, font=f, fill=color + (int(255 * alfa),), anchor="mm")


def colador(d, t, ox=0, oy=0, agujeros=True):
    """Embudo de 3 etapas dibujado con líneas; con agujeros por donde caen puntos."""
    cx = W / 2 + ox
    capas = [(560, 380, 700), (380, 230, 900), (230, 120, 1100)]  # ancho arriba, ancho abajo, y
    for i, (a, b, y) in enumerate(capas):
        y += oy
        d.polygon([(cx - a / 2, y), (cx + a / 2, y), (cx + b / 2, y + 180), (cx - b / 2, y + 180)],
                  outline=LIMA, width=8, fill=(255, 251, 232, 18))
    if agujeros:
        for i, (a, b, y) in enumerate(capas):
            y += oy
            for lado in (-1, 1):
                hx = cx + lado * (a + b) / 4 * 1.0
                hy = y + 90
                d.ellipse((hx - 16, hy - 16, hx + 16, hy + 16), fill=NEGRO, outline=LIMA, width=5)
                # puntos que se escapan por el agujero
                for k in range(3):
                    f = (t * 0.9 + k / 3 + i * 0.21 + (lado + 1) * 0.13) % 1
                    px = hx + lado * (30 + 160 * f)
                    py = hy + 260 * f * f
                    r = 11
                    d.ellipse((px - r, py - r, px + r, py + r), fill=CREMA + (int(255 * (1 - f)),))
    return capas


FIN_09 = 33.4  # termina la voz


def escena_09(t, F):
    im = Image.new("RGB", (W, H), NEGRO)  # RGB: así Pillow mezcla los colores con transparencia
    d = ImageDraw.Draw(im, "RGBA")
    if t >= FIN_09 + 0.25:  # cierre: solo el colador, el CTA va arriba
        colador(d, t, oy=360)
        return im
    # 0-4: gancho
    if t < 4.1:
        a = ease(t / 0.4)
        texto_c(d, 330, "Tu embudo de ventas", SANS(78), BLANCO, a)
        if t > 2.7:
            texto_c(d, 450, "es un colador.", SERIF(150), LIMA, ease((t - 2.7) / 0.3))
        else:
            texto_c(d, 450, "no es un embudo.", SANS(78), BLANCO, ease((t - 1.3) / 0.3))
        colador(d, t, oy=40, agujeros=t > 2.9)
    # 4-11: etapas con número
    elif t < 11.0:
        capas = colador(d, t, oy=-60)
        etq = [("100", "consultas", 4.1), ("¿?", "presupuestos", 6.4), ("¿?", "cierres", 8.4)]
        for (a, b, y), (n, txt, t0) in zip(capas, etq):
            al = ease((t - t0) / 0.35)
            if al > 0:
                y = y - 60 + 90
                d.text((W / 2, y - 20), n, font=SANS(64), fill=LIMA + (int(255 * al),), anchor="mm")
                d.text((W / 2, y + 42), txt, font=SANS7(34), fill=BLANCO + (int(255 * al),), anchor="mm")
        texto_c(d, 330, "Por cada 100 consultas…", SANS(64), BLANCO, ease((t - 4.1) / 0.3))
    # 11-16: ¿por dónde se escapa?
    elif t < 16.0:
        colador(d, t * 1.6, oy=-60)
        texto_c(d, 300, "¿Por dónde", SANS(84), BLANCO, ease((t - 11.0) / 0.3))
        texto_c(d, 410, "se te escapa la plata?", SERIF(104), LIMA, ease((t - 13.4) / 0.3))
    # 16-23.5: tarea del lunes
    elif t < 23.55:
        texto_c(d, 330, "Hacé esto el lunes", SERIF(120), LIMA, ease((t - 16.1) / 0.3))
        items = [("1", "Dibujá las etapas", "de tu proceso comercial", 17.6), ("2", "Anotá qué % pasa", "de una etapa a la otra", 20.2)]
        for k, (n, l1, l2, t0) in enumerate(items):
            al = ease((t - t0) / 0.35)
            if al <= 0:
                continue
            y = 640 + k * 330 + (1 - al) * 40
            d.rounded_rectangle((B.SAFE_X, y, W - B.SAFE_X, y + 260), 36, fill=(255, 251, 232, int(22 * al)),
                                outline=LIMA + (int(255 * al),), width=4)
            d.ellipse((B.SAFE_X + 40, y + 70, B.SAFE_X + 160, y + 190), fill=LIMA + (int(255 * al),))
            d.text((B.SAFE_X + 100, y + 130), n, font=SANS(70), fill=NEGRO + (int(255 * al),), anchor="mm")
            d.text((B.SAFE_X + 200, y + 95), l1, font=SANS(58), fill=BLANCO + (int(255 * al),), anchor="lm")
            d.text((B.SAFE_X + 200, y + 170), l2, font=SANS7(42), fill=BLANCO + (int(200 * al),), anchor="lm")
    # 23.5-27.6: alerta
    elif t < 27.65:
        texto_c(d, 520, "¿No sabés el %?", SANS(84), BLANCO, ease((t - 23.6) / 0.3))
        al = ease((t - 25.5) / 0.3)
        if al > 0:
            s = 0.9 + 0.1 * al
            bw, bh = 820 * s, 300 * s
            d.rounded_rectangle((W / 2 - bw / 2, 760, W / 2 + bw / 2, 760 + bh), 40, fill=LIMA + (int(255 * al),))
            texto_c(d, 760 + bh / 2 - 50, "Ahí tenés tu", SANS(62), NEGRO, al)
            texto_c(d, 760 + bh / 2 + 45, "primera alerta.", SERIF(110), NEGRO, al)
    # 27.6-fin: cambio de frase
    else:
        a1 = ease((t - 27.7) / 0.3)
        texto_c(d, 330, "Dejá de decir", SANS7(48), BLANCO, a1 * 0.8)
        texto_c(d, 430, "“No estamos vendiendo”", SANS(70), GRIS, a1)
        if t > 29.9:
            x = ease((t - 29.9) / 0.35)
            d.line((150, 435, 150 + (W - 300) * x, 435), fill=CREMA, width=9)
        if t > 30.3:
            a2 = ease((t - 30.3) / 0.3)
            texto_c(d, 570, "Empezá a decir", SANS7(48), BLANCO, a2 * 0.8)
            texto_c(d, 680, "“Estamos perdiendo", SERIF(108), LIMA, a2)
            texto_c(d, 790, "ventas acá”", SERIF(108), LIMA, a2)
            capas = colador(d, t, oy=200, agujeros=True)
            if t > 32.0:  # flecha a la etapa que pierde
                a, b, y = capas[1]
                y += 200 + 90
                hx = W / 2 + (a + b) / 4 + 24
                al = ease((t - 32.0) / 0.3)
                d.line((hx + 260, y - 150, hx + 30, y - 15), fill=LIMA + (int(255 * al),), width=12)
                d.polygon([(hx, y), (hx + 70, y - 8), (hx + 30, y - 62)], fill=LIMA + (int(255 * al),))
    return im


# ---------- 10 primera reunión: tomas reales + fotos ----------

PLANOS_10 = [  # (cod, inicio, fin del plano en el reel, desde qué segundo de la toma)
    ("J705", 0.0, 2.55, 1.5),
    ("S08", 2.55, 4.6, 0.0),
    ("J702", 4.6, 9.4, 3.3),
    ("J709", 9.4, 13.0, 4.7),
    ("J707", 13.0, 16.5, 0.3),
    ("J703", 16.5, 20.8, 0.2),
    ("S10", 20.8, 25.25, 0.7),
    ("S07", 25.25, None, None),  # foto con zoom lento
]
TARJETAS_10 = [("1", "Cómo funciona", "realmente tu negocio", 9.55, 13.0), ("2", "Dónde se generan", "los cuellos de botella", 13.15, 16.5),
               ("3", "Qué oportunidades", "no estás aprovechando", 16.6, 20.8)]


def ids():
    c = json.load(open(f"{B.WAU}/catalogo/codigos.json"))
    return {x["cod"]: x["id"] for x in c}


def foto_vertical(src, dst):
    """Foto 3:4 entera (no corta a nadie) sobre la misma foto desenfocada, en 9:16 al doble de tamaño."""
    from PIL import ImageFilter
    f = Image.open(src).convert("RGB")
    fondo = f.resize((2160, round(2160 * f.height / f.width))).crop((0, 0, 2160, 3840)) if f.height / f.width >= 16 / 9 else \
        f.resize((round(3840 * f.width / f.height), 3840))
    fondo = fondo.crop(((fondo.width - 2160) // 2, 0, (fondo.width - 2160) // 2 + 2160, 3840)).filter(ImageFilter.GaussianBlur(60))
    fondo = Image.blend(fondo, Image.new("RGB", fondo.size, NEGRO), 0.35)
    fg = f.resize((2160, round(2160 * f.height / f.width)), Image.LANCZOS)
    fondo.paste(fg, (0, 560))
    fondo.save(dst, quality=92)


def plano_10(T, dur):
    I = ids()
    partes = []
    for k, (cod, a, b, s) in enumerate(PLANOS_10):
        b = dur if b is None else b
        o = f"{T}/v{k:02d}.mp4"
        if s is None:  # foto
            src = f"{T}/foto_{cod}.jpg"
            n = int(round((b - a) * FPS))
            foto_vertical(f"{VO}/fotos/{cod}.jpg", src)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", src, "-vf",
                            f"scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,zoompan=z='1+0.06*on/{n}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={n}:s={W}x{H}:fps={FPS},format=yuv420p",
                            "-frames:v", str(n), "-c:v", "libx264", "-crf", "16", "-preset", "fast", o], check=True)
        else:
            src = f"{RAW}/{I[cod]}.mov"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s), "-i", src, "-t", f"{b - a:.3f}", "-an", "-vf",
                            f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},format=yuv420p",
                            "-c:v", "libx264", "-crf", "16", "-preset", "fast", o], check=True)
        partes.append(o)
    open(f"{T}/vlista.txt", "w").write("".join(f"file '{p}'\n" for p in partes))
    base = f"{T}/vbase.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{T}/vlista.txt", "-c", "copy", base], check=True)
    return base


def tarjetas_10(t):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for n, l1, l2, t0, t1 in TARJETAS_10:
        if not (t0 <= t < t1):
            continue
        al = ease((t - t0) / 0.3) * (1 - ease((t - (t1 - 0.2)) / 0.2))
        y = 330 + (1 - al) * 30
        d.rounded_rectangle((B.SAFE_X, y, W - B.SAFE_X, y + 240), 36, fill=NEGRO + (int(230 * al),))
        d.ellipse((B.SAFE_X + 36, y + 60, B.SAFE_X + 156, y + 180), fill=LIMA + (int(255 * al),))
        d.text((B.SAFE_X + 96, y + 120), n, font=SANS(70), fill=NEGRO + (int(255 * al),), anchor="mm")
        d.text((B.SAFE_X + 196, y + 85), l1, font=SANS(56), fill=BLANCO + (int(255 * al),), anchor="lm")
        d.text((B.SAFE_X + 196, y + 160), l2, font=SERIF(66), fill=LIMA + (int(255 * al),), anchor="lm")
    return im


# ---------- armado ----------

def render(slug, cfg):
    T = f"{B.TMP}/{slug}"
    os.makedirs(T, exist_ok=True)
    words = palabras(slug)
    dur = round(dur_audio(slug) + cfg.get("cola", 0.6), 2)
    n = int(math.ceil(dur * FPS))
    spec = {"slug": slug, "subs_y": cfg["subs_y"]}
    ass = B.subtitulos([dict(w) for w in words], spec, T, dur)

    # capa de gancho / marca / CTA con las mismas piezas que los otros reels
    hk = cfg.get("hook")
    piezas = []
    if hk:
        piezas.append((B.caja(hk["lines"], LIMA + (255,), NEGRO), ("c", hk["y"])))
    B.capa(f"{T}/hook.png", piezas)
    B.capa(f"{T}/marca.png", [(B.logo(150, 0.85), (W - B.SAFE_X - 150, 235))])
    cta = cfg["cta"]
    B.capa(f"{T}/cta.png", [(B.caja([(x, "serif") for x in cta["text"]], NEGRO + (235,), LIMA), ("c", cta["y"]))])
    t_hook = hk["t"] if hk else 0
    t_cta = dur - cta.get("dur", 3.0)

    if slug == "09-colador":
        fondo = f"{T}/anim.mp4"
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", fondo], stdin=subprocess.PIPE)
        for i in range(n):
            p.stdin.write(escena_09(i / FPS, None).tobytes())
        p.stdin.close()
        p.wait()
        entrada = ["-i", fondo]
        extra = ""
    else:
        fondo = plano_10(T, dur)
        tj = f"{T}/tarjetas.mov"
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "qtrle", tj], stdin=subprocess.PIPE)
        for i in range(n):
            p.stdin.write(tarjetas_10(i / FPS).tobytes())
        p.stdin.close()
        p.wait()
        entrada = ["-i", fondo, "-i", tj]
        extra = "tj"

    k = 1 + (1 if extra else 0)
    fc = f"[0:v]trim=0:{dur},setpts=PTS-STARTPTS[v0];"
    cur = "v0"
    if extra:
        fc += "[v0][1:v]overlay=0:0[v0b];"
        cur = "v0b"
    fc += (f"[{cur}]subtitles={ass}:fontsdir={B.FUENTES}[s];"
           f"[s][{k}:v]overlay=0:0:enable='between(t,0,{t_hook})'[a1];"
           f"[a1][{k + 1}:v]overlay=0:0:enable='between(t,{t_hook if hk else 0},{dur})'[a2];"
           f"[a2][{k + 2}:v]overlay=0:0:enable='between(t,{t_cta},{dur})'[v];"
           f"[{k + 3}:a]apad=whole_dur={dur}[a]")
    out = f"{B.OUT}/wau-piloto-{slug}.mp4"
    tmp = f"{T}/tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *entrada, "-i", f"{T}/hook.png", "-i", f"{T}/marca.png", "-i", f"{T}/cta.png",
                    "-i", f"{VO}/{GUION[slug][0]}", "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", str(dur),
                    "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", tmp], check=True)
    m = subprocess.run(["ffmpeg", "-nostats", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    d = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    P = (f"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:"
         f"measured_thresh={d['input_thresh']}:offset={d['target_offset']}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:v", "copy", "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11:{P}:linear=true",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", out], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-vf", "fps=1,scale=216:384,tile=10x4:padding=4", "-frames:v", "1",
                    f"{T}/cuadros.jpg"], check=True)
    print("ok", slug, dur, "s ->", out)


CFG = {
    "09-colador": {"subs_y": 1500, "cola": 2.6, "cta": {"text": ["Mandáselo a quien", "lleva las ventas."], "y": 420, "dur": 2.4}},
    "10-primera-reunion": {"subs_y": 1330, "hook": {"lines": [("¿Qué pasa en la", "sans"), ("primera reunión?", "serif")], "y": 330, "t": 2.5},
                           "cta": {"text": ["Guardalo para", "tu próxima reunión."], "y": 330, "dur": 3.0}},
}

if __name__ == "__main__":
    for s in (sys.argv[1:] or list(CFG)):
        render(s, CFG[s])
