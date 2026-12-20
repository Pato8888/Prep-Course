"""Reels cortos de frase de negocio sobre B-roll real de WAU.

Uso: python3 frases.py [slug ...]
Cada frase sale de algo que WAU ya dijo (ver "fuente" en FRASES). El video de fondo se oscurece un poco,
la frase entra en dos tiempos y queda el logo. Sin audio: la música se elige en Instagram al publicar.
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
WAU = os.path.dirname(AQUI)
FUENTES = f"{WAU}/marca/fuentes"
LOGO = f"{WAU}/marca/WAU_imagotipo_lima.png"
RAW = os.environ.get("WAU_RAW", "/tmp/claude-0/s/113425466651/scratchpad/raw")
TMP = os.environ.get("WAU_TMP", "/tmp/claude-0/s/113425466651/scratchpad/frases")
OUT = f"{AQUI}/render"
W, H, FPS = 1080, 1920, 30
NEGRO, LIMA, BLANCO = (35, 31, 31), (212, 252, 89), (255, 251, 232)
SANS = ImageFont.truetype(f"{FUENTES}/inter-tight-latin-800-normal.ttf", 76)
SERIF = ImageFont.truetype(f"{FUENTES}/instrument-serif-latin-400-italic.ttf", 104)

# planos: (código del catálogo, desde, hasta). parte1 en sans blanco, parte2 en serif lima.
FRASES = [
    {"slug": "01-registra", "parte1": ["Si no se registra,"], "parte2": ["nunca pasó."],
     "planos": [("S10", 0.9, 8.0)], "fuente": "Reel de seguimiento (Crudo Diciembre, D07)"},
    {"slug": "02-precio", "parte1": ["El precio es lo primero", "que te dicen."], "parte2": ["Casi nunca", "es lo único."],
     "planos": [("J705", 0.4, 4.4), ("S08", 0.0, 3.4)], "fuente": "Llamada de precios (Crudo Diciembre, D01)"},
    {"slug": "03-no-a-tiempo", "parte1": ["Un no a tiempo"], "parte2": ["también sirve."],
     "planos": [("S11", 1.6, 8.6)], "fuente": "Reel de seguimiento (Crudo Diciembre, D06)"},
    {"slug": "04-crm", "parte1": ["Un CRM no te ordena", "las ventas."], "parte2": ["Te muestra", "el desorden."],
     "planos": [("J703", 0.0, 4.6), ("S10", 4.0, 7.0)], "fuente": "Dirección creativa de WAU (Toro), hooks"},
    {"slug": "05-realidad", "parte1": ["Cada empresa necesita", "una estrategia"], "parte2": ["construida sobre", "su propia realidad."],
     "planos": [("J709", 0.4, 8.2)], "fuente": "Audio de WAU del 17/07 (Trello, \"INST. Un día con Wau\")"},
    {"slug": "06-perdiendo", "parte1": ["No es “no estamos", "vendiendo”."], "parte2": ["Es “estamos perdiendo", "ventas acá”."],
     "planos": [("V18", 0.4, 5.8), ("J707", 0.4, 3.4)], "fuente": "Carrusel del embudo (Trello de WAU)"},
]


FRASES2 = [
    {"slug": "v2-01-mejor-vendedor", "parte1": ["Tu mejor vendedor", "no es tu mayor activo."], "parte2": ["Es tu mayor riesgo."],
     "planos": [("S10", 0.9, 8.6)]},
    {"slug": "v2-02-ayudantes", "parte1": ["Si para vender más", "tenés que estar vos,", "no tenés un equipo."], "parte2": ["Tenés ayudantes."],
     "planos": [("S11", 0.5, 9.0)]},
    {"slug": "v2-03-te-aviso", "parte1": ["Nadie te dice que no."], "parte2": ["Te dicen", "“lo veo y te aviso”."],
     "planos": [("J705", 0.3, 5.8), ("S08", 0.0, 2.5)]},
    {"slug": "v2-04-precio", "parte1": ["Bajar el precio"], "parte2": ["es la forma más cara", "de vender."],
     "planos": [("J709", 0.4, 8.2)]},
    {"slug": "v2-05-socios", "parte1": ["Los socios no discuten", "por plata."], "parte2": ["Discuten porque miran", "números distintos."],
     "planos": [("V18", 0.3, 5.8), ("S11", 1.0, 4.5)]},
    {"slug": "v2-06-facturar", "parte1": ["Facturar más"], "parte2": ["no es lo mismo", "que vender mejor."],
     "planos": [("J703", 0.0, 4.6), ("S10", 4.0, 7.0)]},
    {"slug": "v2-07-dos-veces", "parte1": ["Una venta perdida", "sin motivo anotado"], "parte2": ["se pierde dos veces."],
     "planos": [("S08", 0.0, 5.9), ("J707", 0.4, 2.4)]},
    {"slug": "v2-08-seguimiento", "parte1": ["Hacer seguimiento", "no es insistir."], "parte2": ["Es tener un motivo", "para volver a llamar."],
     "planos": [("V18", 0.3, 5.8), ("J707", 2.5, 6.0)]},
]


def ids():
    return {x["cod"]: x["id"] for x in json.load(open(f"{WAU}/catalogo/codigos.json"))}


def bloque(lineas, font, color, sombra=True):
    """Texto centrado en una capa transparente del ancho del video."""
    d0 = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    alto = int(font.size * 1.12)
    im = Image.new("RGBA", (W, alto * len(lineas) + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, t in enumerate(lineas):
        w = d0.textlength(t, font=font)
        assert w <= W - 180, ("línea demasiado ancha", t, w)
        y = 10 + i * alto + alto / 2
        if sombra:
            d.text((W / 2 + 3, y + 4), t, font=font, fill=(0, 0, 0, 150), anchor="mm")
        d.text((W / 2, y), t, font=font, fill=color + (255,), anchor="mm")
    return im


def capas(f, T):
    p1 = bloque(f["parte1"], SANS, BLANCO)
    p2 = bloque(f["parte2"], SERIF, LIMA)
    total = p1.height + 30 + p2.height
    y0 = 860 - total // 2  # centrado un poco arriba de la mitad: lejos de la UI de Instagram
    a = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    a.alpha_composite(p1, (0, y0))
    a.save(f"{T}/t1.png")
    b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    b.alpha_composite(p2, (0, y0 + p1.height + 30))
    b.save(f"{T}/t2.png")
    lg = Image.open(LOGO)
    lg = lg.crop(lg.getbbox())
    lg = lg.resize((190, round(190 * lg.height / lg.width)), Image.LANCZOS)
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    c.alpha_composite(lg, ((W - 190) // 2, 1420))
    c.save(f"{T}/logo.png")


def fondo(f, T):
    I = ids()
    partes = []
    for k, (cod, a, b) in enumerate(f["planos"]):
        o = f"{T}/b{k}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-i", f"{RAW}/{I[cod]}.mov", "-t", f"{b - a:.3f}", "-an",
                        "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},"
                               "eq=brightness=-0.06:saturation=0.9,format=yuv420p",
                        "-c:v", "libx264", "-crf", "16", "-preset", "fast", o], check=True)
        partes.append(o)
    open(f"{T}/lista.txt", "w").write("".join(f"file '{p}'\n" for p in partes))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{T}/lista.txt", "-c", "copy",
                    f"{T}/fondo.mp4"], check=True)
    return sum(b - a for _, a, b in f["planos"])


def build(f):
    T = f"{TMP}/{f['slug']}"
    os.makedirs(T, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    capas(f, T)
    dur = round(fondo(f, T), 2)
    t2 = 1.0 + 0.6 * len(f["parte1"])  # la segunda parte entra cuando ya se leyó la primera
    fc = (f"[0:v]drawbox=x=0:y=0:w=iw:h=ih:color=black@0.46:t=fill[bg];"
          f"[1:v]format=rgba,fade=t=in:st=0.35:d=0.45:alpha=1[a];"
          f"[2:v]format=rgba,fade=t=in:st={t2}:d=0.45:alpha=1[b];"
          f"[3:v]format=rgba,fade=t=in:st={t2 + 0.6}:d=0.5:alpha=1[c];"
          f"[bg][a]overlay=0:0[x];[x][b]overlay=0:0[y];[y][c]overlay=0:0,fade=t=out:st={dur - 0.35}:d=0.35[v]")
    out = f"{OUT}/wau-frase-{f['slug']}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{T}/fondo.mp4",
                    "-loop", "1", "-t", str(dur), "-i", f"{T}/t1.png", "-loop", "1", "-t", str(dur), "-i", f"{T}/t2.png",
                    "-loop", "1", "-t", str(dur), "-i", f"{T}/logo.png",
                    "-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=48000:cl=stereo",
                    "-filter_complex", fc, "-map", "[v]", "-map", "4:a", "-t", str(dur),
                    "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(dur - 1.0), "-i", out, "-frames:v", "1",
                    "-vf", "scale=270:480", f"{T}/final.png"], check=True)
    print("ok", f["slug"], dur, "s ->", out)


if __name__ == "__main__":
    pedidas = sys.argv[1:]
    lista = FRASES2 if pedidas[:1] == ["v2"] else FRASES
    pedidas = pedidas[1:] if pedidas[:1] == ["v2"] else pedidas
    for f in lista:
        if not pedidas or f["slug"] in pedidas:
            build(f)
