"""Reels sin voz para WAU: formatos animados sobre B-roll real desenfocado.

Uso: python3 formatos.py [chat|cuenta|checklist ...]
Cada formato se dibuja cuadro por cuadro con PIL (capa transparente) y se monta sobre un plano real
de WAU, oscurecido y desenfocado, con la música de ElevenLabs.
Todo el contenido sale del método de WAU (seguimiento, precio, dependencia del dueño); los números de
"cuenta" son un ejemplo redondo y así se aclara en pantalla.
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
WAU = os.path.dirname(AQUI)
F = f"{WAU}/marca/fuentes"
LOGO = f"{WAU}/marca/WAU_imagotipo_lima.png"
RAW = os.environ.get("WAU_RAW", "/tmp/claude-0/s/113425466651/scratchpad/raw")
TMP = os.environ.get("WAU_TMP", "/tmp/claude-0/s/113425466651/scratchpad/formatos")
MUSICA = os.environ.get("WAU_MUSICA", "/tmp/claude-0/s/113425466651/scratchpad/frases/musica.mp3")
OUT = f"{AQUI}/render"
W, H, FPS = 1080, 1920, 30
NEGRO, LIMA, BLANCO, CREMA = (35, 31, 31), (212, 252, 89), (255, 251, 232), (249, 197, 172)
GRIS = (150, 144, 140)


def fuente(peso, tam):
    return ImageFont.truetype(f"{F}/inter-tight-latin-{peso}-normal.ttf", tam)


def serif(tam):
    return ImageFont.truetype(f"{F}/instrument-serif-latin-400-italic.ttf", tam)


def prog(t, a, d):
    return max(0.0, min(1.0, (t - a) / d)) if d > 0 else float(t >= a)


def ease(x):
    return 1 - (1 - x) ** 3


def pop(x):
    """Entrada con un leve rebote (0→1, pasa por ~1.08)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    return ease(x) + 0.35 * (x * (1 - x)) * 1.2


def wrap(texto, font, maxw):
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    lineas, cur = [], ""
    for p in texto.split():
        prueba = (cur + " " + p).strip()
        if d.textlength(prueba, font=font) <= maxw:
            cur = prueba
        else:
            lineas.append(cur)
            cur = p
    lineas.append(cur)
    return lineas


def capa():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def pegar(base, im, x, y, alpha=1.0):
    if alpha <= 0:
        return
    if alpha < 1:
        im = im.copy()
        a = im.getchannel("A").point(lambda v: int(v * alpha))
        im.putalpha(a)
    base.alpha_composite(im, (int(x), int(y)))


def texto_centrado(lineas, font, color, ancho=W, inter=1.15, sombra=True):
    alto = int(font.size * inter)
    im = Image.new("RGBA", (ancho, alto * len(lineas) + 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, t in enumerate(lineas):
        assert d.textlength(t, font=font) <= ancho - 160, ("línea ancha", t)
        y = 12 + i * alto + alto / 2
        if sombra:
            d.text((ancho / 2 + 3, y + 4), t, font=font, fill=(0, 0, 0, 160), anchor="mm")
        d.text((ancho / 2, y), t, font=font, fill=color + (255,), anchor="mm")
    return im


_logo = None


def logo(ancho=170):
    global _logo
    if _logo is None:
        lg = Image.open(LOGO).convert("RGBA")
        _logo = lg.crop(lg.getbbox())
    return _logo.resize((ancho, round(ancho * _logo.height / _logo.width)), Image.LANCZOS)


def tilde(d, x, y, s, color, ancho=8, prog_=1.0):
    """Tilde dibujado (x,y = esquina sup. izq. de un cuadro de lado s)."""
    p1, p2, p3 = (x + s * 0.22, y + s * 0.52), (x + s * 0.43, y + s * 0.72), (x + s * 0.80, y + s * 0.30)
    if prog_ <= 0:
        return
    k = min(1.0, prog_ * 2)
    d.line([p1, (p1[0] + (p2[0] - p1[0]) * k, p1[1] + (p2[1] - p1[1]) * k)], fill=color, width=ancho)
    if prog_ > 0.5:
        k = (prog_ - 0.5) * 2
        d.line([p2, (p2[0] + (p3[0] - p2[0]) * k, p2[1] + (p3[1] - p2[1]) * k)], fill=color, width=ancho)


# ---------------------------------------------------------------- 1. CHAT
def chat_frames(D):
    hook = texto_centrado(["El chat que todos tuvimos."], fuente(800, 62), BLANCO)
    PX0, PX1, PY0, PY1 = 150, 930, 400, 1450
    HEAD = 120
    f_msg, f_sep, f_meta = fuente(500, 38), fuente(700, 28), fuente(500, 26)
    f_name, f_sub = fuente(700, 40), fuente(500, 28)
    # (t, tipo, texto, visto_en)
    items = [
        (0.7, "sep", "LUNES", None),
        (1.0, "yo", "¡Hola! Te paso el presupuesto que hablamos.", None),
        (2.0, "el", "Genial, lo veo y te aviso", None),
        (3.3, "sep", "JUEVES", None),
        (3.6, "yo", "¿Lo pudiste ver?", 4.2),
        (4.9, "sep", "LUNES SIGUIENTE", None),
        (5.2, "yo", "¿Novedades con el presupuesto?", 5.8),
        (6.5, "sep", "14 DÍAS DESPUÉS", None),
        (6.8, "yo", "¿Seguimos?", 7.4),
    ]
    # maqueta: medidas de cada burbuja
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    lay, y = [], 0
    for t, tipo, txt, visto in items:
        if tipo == "sep":
            h = 70
        else:
            lin = wrap(txt, f_msg, 500)
            bw = max(d0.textlength(l, font=f_msg) for l in lin) + 56
            bh = len(lin) * 48 + 40
            h = bh + (40 if visto else 18)
            lay.append((t, tipo, txt, visto, y, lin, bw, bh))
            y += h
            continue
        lay.append((t, tipo, txt, visto, y, None, 0, 0))
        y += h
    vista_alto = PY1 - PY0 - HEAD - 40
    fin_chat = 8.4
    for i in range(int(D * FPS)):
        t = i / FPS
        c = capa()
        pegar(c, hook, 0, 250, ease(prog(t, 0.1, 0.4)))
        # teléfono
        tel = Image.new("RGBA", (PX1 - PX0, PY1 - PY0), (0, 0, 0, 0))
        dt = ImageDraw.Draw(tel)
        dt.rounded_rectangle([0, 0, tel.width - 1, tel.height - 1], 56, fill=(22, 19, 19, 245), outline=(70, 64, 62, 255), width=3)
        dt.rounded_rectangle([0, 0, tel.width - 1, HEAD], 56, fill=(40, 36, 36, 255))
        dt.rectangle([0, HEAD - 56, tel.width - 1, HEAD], fill=(40, 36, 36, 255))
        dt.ellipse([36, 26, 104, 94], fill=CREMA)
        dt.text((70, 60), "C", font=fuente(800, 36), fill=NEGRO, anchor="mm")
        dt.text((126, 44), "Cliente", font=f_name, fill=BLANCO, anchor="lm")
        sub = "últ. vez hace 14 días" if t >= 7.4 else "en línea"
        dt.text((126, 84), sub, font=f_sub, fill=GRIS, anchor="lm")
        # contenido con scroll
        visibles = [l for l in lay if t >= l[0]]
        if visibles:
            ult = visibles[-1]
            fondo_ult = ult[4] + (ult[7] + (40 if ult[3] else 18) if ult[1] != "sep" else 70)
            # scroll suave
            objetivo = max(0, fondo_ult - vista_alto)
        else:
            objetivo = 0
        # suavizado: interpola desde el objetivo anterior
        if not hasattr(chat_frames, "_sc"):
            chat_frames._sc = 0.0
        chat_frames._sc += (objetivo - chat_frames._sc) * 0.22
        sc = chat_frames._sc
        cont = Image.new("RGBA", (tel.width, vista_alto + 30), (0, 0, 0, 0))
        dc = ImageDraw.Draw(cont)
        for (t0, tipo, txt, visto, yy, lin, bw, bh) in visibles:
            a = ease(prog(t, t0, 0.3))
            yy = yy - sc + (1 - a) * 30 + 14
            col_a = int(255 * a)
            if tipo == "sep":
                tw = dc.textlength(txt, font=f_sep) + 40
                x0 = (tel.width - tw) / 2
                dc.rounded_rectangle([x0, yy + 12, x0 + tw, yy + 54], 21, fill=(48, 44, 44, col_a))
                dc.text((tel.width / 2, yy + 33), txt, font=f_sep, fill=GRIS + (col_a,), anchor="mm")
                continue
            if tipo == "yo":
                x0 = tel.width - 34 - bw
                fill, tc = LIMA, NEGRO
            else:
                x0 = 34
                fill, tc = BLANCO, NEGRO
            dc.rounded_rectangle([x0, yy, x0 + bw, yy + bh], 30, fill=fill + (col_a,))
            for k, l in enumerate(lin):
                dc.text((x0 + 28, yy + 20 + k * 48 + 24), l, font=f_msg, fill=tc + (col_a,), anchor="lm")
            if visto:
                v = prog(t, visto, 0.3)
                if v > 0:
                    va = int(255 * v * a)
                    dc.text((x0 + bw - 4, yy + bh + 20), "Visto", font=f_meta, fill=LIMA + (va,), anchor="rm")
        tel.alpha_composite(cont, (0, HEAD + 10))
        # el teléfono se apaga al final
        osc = prog(t, fin_chat, 0.6)
        pegar(c, tel, PX0, PY0, ease(prog(t, 0.2, 0.4)) * (1 - osc))
        # placa final
        if t >= fin_chat:
            p1 = texto_centrado(["Ese “te aviso”"], fuente(800, 84), BLANCO)
            p2 = texto_centrado(["era un no."], serif(150), LIMA)
            pegar(c, p1, 0, 700 + (1 - ease(prog(t, fin_chat + 0.2, 0.4))) * 30, ease(prog(t, fin_chat + 0.2, 0.4)))
            pegar(c, p2, 0, 810, ease(prog(t, fin_chat + 0.9, 0.4)))
            p3 = texto_centrado(["Si no hay fecha de seguimiento,", "no hay seguimiento."], fuente(700, 44), BLANCO)
            pegar(c, p3, 0, 1050, ease(prog(t, fin_chat + 2.0, 0.4)))
            lg = logo()
            pegar(c, lg, (W - lg.width) / 2, 1330, ease(prog(t, fin_chat + 3.0, 0.5)))
        yield c


# ---------------------------------------------------------------- 2. CUENTA
def cuenta_frames(D):
    h1 = texto_centrado(["Antes de dar un descuento,"], fuente(800, 64), BLANCO)
    h2 = texto_centrado(["hacé esta cuenta."], serif(110), LIMA)
    f_lab, f_val, f_nota = fuente(500, 46), fuente(800, 84), fuente(500, 28)
    CX0, CX1, CY0 = 140, 940, 600
    filas = [("Precio", 100, 90), ("Costo", 80, 80), ("Te queda", 20, 10)]
    T_BADGE, T_BAJA = 3.2, 3.7
    for i in range(int(D * FPS)):
        t = i / FPS
        c = capa()
        d = ImageDraw.Draw(c)
        pegar(c, h1, 0, 300, ease(prog(t, 0.1, 0.4)))
        pegar(c, h2, 0, 380, ease(prog(t, 0.6, 0.4)))
        ac = ease(prog(t, 1.1, 0.4))
        if ac > 0:
            card = Image.new("RGBA", (CX1 - CX0, 560), (0, 0, 0, 0))
            dc = ImageDraw.Draw(card)
            dc.rounded_rectangle([0, 0, card.width - 1, card.height - 1], 44, fill=NEGRO + (235,), outline=(80, 74, 72, 255), width=3)
            b = ease(prog(t, T_BAJA, 1.0))
            for k, (lab, v0, v1) in enumerate(filas):
                y = 70 + k * 150 + (40 if k == 2 else 0)
                val = round(v0 + (v1 - v0) * b)
                col = BLANCO
                if k == 2 and b > 0:
                    col = tuple(int(BLANCO[j] + (CREMA[j] - BLANCO[j]) * b) for j in range(3))
                if k == 0 and b > 0:
                    col = LIMA
                dc.text((60, y + 42), lab, font=f_lab, fill=GRIS if k < 2 else BLANCO, anchor="lm")
                dc.text((card.width - 60, y + 42), str(val), font=f_val, fill=col, anchor="rm")
                if k == 1:
                    dc.line([60, y + 125, card.width - 60, y + 125], fill=(90, 84, 82), width=3)
            card_y = CY0 + (1 - ac) * 40
            pegar(c, card, CX0, card_y, ac)
            # badge -10%
            pb = pop(prog(t, T_BADGE, 0.35))
            if pb > 0:
                bw, bh = int(220 * pb), int(96 * pb)
                if bw > 10:
                    bd = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
                    db = ImageDraw.Draw(bd)
                    db.rounded_rectangle([0, 0, bw - 1, bh - 1], bh // 2, fill=LIMA)
                    db.text((bw / 2, bh / 2), "-10%", font=fuente(800, max(10, int(58 * pb))), fill=NEGRO, anchor="mm")
                    pegar(c, bd, 560 - bw / 2 + 110, card_y - 50 - bh / 2 + 48)
            nota = texto_centrado(["Ejemplo con números redondos."], f_nota, GRIS, sombra=False)
            pegar(c, nota, 0, card_y + 575, ac)
        # textos de abajo, en dos tiempos
        a1 = ease(prog(t, 5.0, 0.4)) * (1 - prog(t, 8.0, 0.3))
        a2 = ease(prog(t, 5.8, 0.4)) * (1 - prog(t, 8.0, 0.3))
        pegar(c, texto_centrado(["Bajaste el precio 10%."], fuente(700, 52), BLANCO), 0, 1250, a1)
        pegar(c, texto_centrado(["Tu ganancia, a la mitad."], serif(96), LIMA), 0, 1320, a2)
        a3 = ease(prog(t, 8.3, 0.4))
        a4 = ease(prog(t, 9.0, 0.4))
        pegar(c, texto_centrado(["Para ganar lo mismo"], fuente(700, 52), BLANCO), 0, 1250, a3)
        pegar(c, texto_centrado(["tenés que vender el doble."], serif(88), LIMA), 0, 1320, a4)
        lg = logo(150)
        pegar(c, lg, (W - lg.width) / 2, 1460, ease(prog(t, 10.6, 0.5)))
        yield c


# ---------------------------------------------------------------- 3. CHECKLIST
def checklist_frames(D):
    h1 = texto_centrado(["¿Tu empresa", "depende de vos?"], fuente(800, 76), BLANCO)
    h2 = texto_centrado(["Contá cuántas te pasan."], serif(84), LIMA)
    f_it = fuente(700, 44)
    items = [
        "Las ventas grandes las cerrás vos.",
        "Si faltás una semana, se frena todo.",
        "Nadie sabe bien qué hace tu mejor vendedor.",
        "Los precios especiales los aprobás vos.",
        "Lo que funciona en ventas está en tu cabeza.",
    ]
    Y0, PASO, BOX = 660, 150, 76
    T_IT = [1.6 + 1.45 * k for k in range(5)]
    T_FIN = T_IT[-1] + 1.7
    for i in range(int(D * FPS)):
        t = i / FPS
        c = capa()
        d = ImageDraw.Draw(c)
        pegar(c, h1, 0, 250, ease(prog(t, 0.1, 0.4)))
        pegar(c, h2, 0, 445, ease(prog(t, 0.7, 0.4)))
        apagar = 1 - ease(prog(t, T_FIN, 0.5))
        for k, txt in enumerate(items):
            a = ease(prog(t, T_IT[k], 0.35)) * apagar
            if a <= 0:
                continue
            y = Y0 + k * PASO
            fila = Image.new("RGBA", (W, PASO), (0, 0, 0, 0))
            df = ImageDraw.Draw(fila)
            x = 110
            ch = prog(t, T_IT[k] + 0.65, 0.35)
            if ch > 0:
                s = BOX * (0.9 + 0.1 * pop(ch))
                off = (BOX - s) / 2
                df.rounded_rectangle([x + off, 30 + off, x + off + s, 30 + off + s], 18, fill=LIMA)
                tilde(df, x, 30, BOX, NEGRO, 9, ch)
            else:
                df.rounded_rectangle([x, 30, x + BOX, 30 + BOX], 18, outline=BLANCO, width=5)
            lin = wrap(txt, f_it, 720)
            for j, l in enumerate(lin):
                yy = 30 + BOX / 2 + (j - (len(lin) - 1) / 2) * 52
                df.text((x + BOX + 34 + 2, yy + 3), l, font=f_it, fill=(0, 0, 0, 150), anchor="lm")
                df.text((x + BOX + 34, yy), l, font=f_it, fill=BLANCO, anchor="lm")
            pegar(c, fila, (1 - a) * -30, y, a)
        if t >= T_FIN:
            p1 = texto_centrado(["Si tildaste 3 o más,"], fuente(800, 72), BLANCO)
            p2 = texto_centrado(["el techo sos vos."], serif(140), LIMA)
            p3 = texto_centrado(["Mandáselo a tu socio."], fuente(700, 44), BLANCO)
            pegar(c, p1, 0, 820, ease(prog(t, T_FIN + 0.3, 0.4)))
            pegar(c, p2, 0, 915, ease(prog(t, T_FIN + 0.9, 0.4)))
            pegar(c, p3, 0, 1130, ease(prog(t, T_FIN + 1.9, 0.4)))
            lg = logo()
            pegar(c, lg, (W - lg.width) / 2, 1300, ease(prog(t, T_FIN + 2.6, 0.5)))
        yield c


# ---------------------------------------------------------------- 2b. CUENTA (dos casos lado a lado)
def tarjeta_caso(titulo, col_tit, filas, ancho, resalte=None):
    """filas: [(etiqueta, valor, color)]. resalte: color del recuadro de la última fila."""
    f_t, f_l, f_v = fuente(800, 32), fuente(500, 38), fuente(800, 74)
    im = Image.new("RGBA", (ancho, 500), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, ancho - 1, 499], 40, fill=NEGRO + (238,), outline=(80, 74, 72, 255), width=3)
    tw = d.textlength(titulo, font=f_t) + 44
    d.rounded_rectangle([(ancho - tw) / 2, 30, (ancho + tw) / 2, 86], 28, fill=col_tit)
    d.text((ancho / 2, 58), titulo, font=f_t, fill=NEGRO, anchor="mm")
    for k, (lab, val, col) in enumerate(filas):
        y = 150 + k * 112 + (24 if k == 2 else 0)
        if k == 2:
            d.line([36, y - 40, ancho - 36, y - 40], fill=(90, 84, 82), width=3)
            if resalte:
                d.rounded_rectangle([20, y - 26, ancho - 20, y + 64], 22, outline=resalte, width=5)
        d.text((44, y + 19), lab, font=f_l, fill=BLANCO if k == 2 else GRIS, anchor="lm")
        d.text((ancho - 44, y + 19), str(val), font=f_v, fill=col, anchor="rm")
    return im


def bloques(n, color, lado=110):
    im = Image.new("RGBA", (n * lado + (n - 1) * 24, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for k in range(n):
        x = k * (lado + 24)
        d.rounded_rectangle([x, 0, x + lado, lado], 26, fill=color)
        d.text((x + lado / 2, lado / 2), "$", font=fuente(800, 60), fill=NEGRO, anchor="mm")
    return im


def cuenta2_frames(D):
    h1 = texto_centrado(["Antes de dar un descuento,"], fuente(800, 64), BLANCO)
    h2 = texto_centrado(["hacé esta cuenta."], serif(110), LIMA)
    AN, XL, XR, Y = 440, 80, 560, 540
    izq = tarjeta_caso("SIN DESCUENTO", BLANCO, [("Precio", 100, BLANCO), ("Costo", 80, BLANCO), ("Te queda", 20, LIMA)], AN)
    nota = texto_centrado(["Ejemplo con números redondos."], fuente(500, 28), GRIS, sombra=False)
    T_IZQ, T_DER, T_BAJA, T_MITAD, T_VENTAS, T_FIN = 1.0, 2.6, 3.2, 4.6, 6.6, 10.4
    for i in range(int(D * FPS)):
        t = i / FPS
        c = capa()
        fin = 1 - ease(prog(t, T_FIN, 0.4))
        pegar(c, h1, 0, 280, ease(prog(t, 0.1, 0.4)))
        pegar(c, h2, 0, 360, ease(prog(t, 0.6, 0.4)))
        a = ease(prog(t, T_IZQ, 0.4))
        res = LIMA if t >= T_MITAD else None
        izq_ = tarjeta_caso("SIN DESCUENTO", BLANCO, [("Precio", 100, BLANCO), ("Costo", 80, BLANCO), ("Te queda", 20, LIMA)], AN, res)
        pegar(c, izq_, XL, Y + (1 - a) * 40, a * fin)
        b = ease(prog(t, T_DER, 0.4))
        if b > 0:
            k = ease(prog(t, T_BAJA, 1.0))
            der = tarjeta_caso("CON 10% MENOS", CREMA,
                               [("Precio", round(100 - 10 * k), CREMA if k > 0 else BLANCO), ("Costo", 80, BLANCO),
                                ("Te queda", round(20 - 10 * k), CREMA)], AN, CREMA if t >= T_MITAD else None)
            pegar(c, der, XR, Y + (1 - b) * 40, b * fin)
        pegar(c, nota, 0, Y + 512, a * fin)
        # "la mitad" entre las dos tarjetas
        m = ease(prog(t, T_MITAD + 0.3, 0.4)) * (1 - prog(t, T_VENTAS - 0.3, 0.3))
        pegar(c, texto_centrado(["De 20 a 10: la mitad."], serif(100), CREMA), 0, 1100, m)
        # cuántas ventas hacen falta para ganar 20
        v = ease(prog(t, T_VENTAS, 0.4)) * fin
        pegar(c, texto_centrado(["Para ganar 20:"], fuente(700, 50), BLANCO), 0, 1090, v)
        b1 = bloques(1, LIMA)
        pegar(c, b1, XL + (AN - b1.width) / 2, 1190, pop(prog(t, T_VENTAS + 0.4, 0.35)) * fin)
        for n in (1, 2):
            if t >= T_VENTAS + 0.4 + 0.5 * n:
                bb = bloques(n, CREMA)
                pegar(c, bb, XR + (AN - bb.width) / 2, 1190, fin)
        f_v = fuente(700, 38)
        pegar(c, texto_centrado(["1 venta"], f_v, LIMA, ancho=AN), XL, 1310, ease(prog(t, T_VENTAS + 0.6, 0.3)) * fin)
        pegar(c, texto_centrado(["2 ventas"], f_v, CREMA, ancho=AN), XR, 1310, ease(prog(t, T_VENTAS + 1.6, 0.3)) * fin)
        # cierre
        if t >= T_FIN:
            p1 = texto_centrado(["Bajar 10% el precio"], fuente(800, 70), BLANCO)
            p2 = texto_centrado(["te obliga a vender", "el doble."], serif(118), LIMA)
            pegar(c, p1, 0, 720, ease(prog(t, T_FIN + 0.3, 0.4)))
            pegar(c, p2, 0, 810, ease(prog(t, T_FIN + 0.9, 0.4)))
            pegar(c, nota, 0, 1090, ease(prog(t, T_FIN + 1.2, 0.4)))
            lg = logo()
            pegar(c, lg, (W - lg.width) / 2, 1250, ease(prog(t, T_FIN + 1.8, 0.5)))
        yield c


# ---------------------------------------------------------------- 4. ESTO VS ESTO
def burbuja(texto, ancho_max, fill, tc, font):
    lin = wrap(texto, font, ancho_max - 48)
    d0 = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    bw = int(max(d0.textlength(l, font=font) for l in lin) + 48)
    alto = int(font.size * 1.25)
    bh = len(lin) * alto + 34
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], 26, fill=fill)
    for k, l in enumerate(lin):
        d.text((24, 17 + k * alto + alto / 2), l, font=font, fill=tc, anchor="lm")
    return im


def vs_frames(D):
    h1 = texto_centrado(["La reunión de ventas del lunes."], fuente(800, 58), BLANCO)
    f_h, f_b = fuente(800, 40), fuente(500, 34)
    CW, XL, XR, Y0 = 470, 50, 560, 520
    izq = [(1.6, "jefe", "¿Cómo venimos?"), (2.6, "eq", "Bien, hay varias cosas andando."),
           (3.8, "eq", "Un par están por cerrar."), (5.0, "eq", "Este mes viene bien, creo.")]
    der = [(1.6, "jefe", "¿Cómo venimos?"), (2.6, "eq", "12 presupuestos abiertos."),
           (3.8, "eq", "4 sin seguimiento hace 2 semanas. Hoy los llamamos."),
           (5.0, "eq", "2 cierran esta semana.")]
    T_FIN = 8.2
    for i in range(int(D * FPS)):
        t = i / FPS
        c = capa()
        d = ImageDraw.Draw(c)
        fin = 1 - ease(prog(t, T_FIN, 0.4))
        pegar(c, h1, 0, 270, ease(prog(t, 0.1, 0.4)))
        a = ease(prog(t, 0.7, 0.4)) * fin
        for x, tit, col in ((XL, "ASÍ NO", CREMA), (XR, "ASÍ SÍ", LIMA)):
            pil = Image.new("RGBA", (CW, 70), (0, 0, 0, 0))
            dp = ImageDraw.Draw(pil)
            tw = dp.textlength(tit, font=f_h) + 50
            dp.rounded_rectangle([(CW - tw) / 2, 0, (CW + tw) / 2, 68], 34, fill=col)
            dp.text((CW / 2, 34), tit, font=f_h, fill=NEGRO, anchor="mm")
            pegar(c, pil, x, 400, a)
        if a > 0:
            d.line([W / 2, 400, W / 2, 400 + 1000 * a], fill=(255, 251, 232, int(90 * fin)), width=3)
        for x, lista, col in ((XL, izq, CREMA), (XR, der, LIMA)):
            y = Y0 + 30
            for t0, quien, txt in lista:
                if t < t0:
                    break
                e = ease(prog(t, t0, 0.3))
                if quien == "jefe":
                    bb = burbuja(txt, CW - 60, (70, 64, 62, 255), BLANCO, f_b)
                    bx = x + 10
                else:
                    bb = burbuja(txt, CW - 60, col + (255,), NEGRO, f_b)
                    bx = x + CW - bb.width - 10
                pegar(c, bb, bx, y + (1 - e) * 24, e * fin)
                y += bb.height + 22
        if t >= T_FIN:
            p1 = texto_centrado(["Una reunión de ventas"], fuente(800, 70), BLANCO)
            p2 = texto_centrado(["sin números", "es una charla."], serif(126), LIMA)
            p3 = texto_centrado(["Llevá a la próxima: abiertos, vencidos", "y los que cierran esta semana."], fuente(700, 40), BLANCO)
            pegar(c, p1, 0, 640, ease(prog(t, T_FIN + 0.3, 0.4)))
            pegar(c, p2, 0, 730, ease(prog(t, T_FIN + 0.9, 0.4)))
            pegar(c, p3, 0, 1060, ease(prog(t, T_FIN + 1.9, 0.4)))
            lg = logo()
            pegar(c, lg, (W - lg.width) / 2, 1260, ease(prog(t, T_FIN + 2.6, 0.5)))
        yield c


# ---------------------------------------------------------------- 5. ELEGÍ A O B
def opcion(letra, texto, estado, ancho=860):
    """estado: 0 normal, 1 correcta, -1 descartada."""
    f_l, f_t = fuente(800, 56), fuente(700, 44)
    lin = wrap(texto, f_t, ancho - 200)
    h = max(150, len(lin) * 56 + 70)
    im = Image.new("RGBA", (ancho, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fondo = {0: NEGRO + (235,), 1: LIMA + (255,), -1: NEGRO + (150,)}[estado]
    borde = {0: (90, 84, 82, 255), 1: LIMA + (255,), -1: (60, 56, 56, 160)}[estado]
    tc = {0: BLANCO, 1: NEGRO, -1: (120, 114, 110)}[estado]
    d.rounded_rectangle([0, 0, ancho - 1, h - 1], 36, fill=fondo, outline=borde, width=3)
    d.ellipse([34, h / 2 - 44, 122, h / 2 + 44], fill=NEGRO if estado == 1 else LIMA if estado == 0 else (70, 64, 62))
    d.text((78, h / 2), letra, font=f_l, fill=LIMA if estado == 1 else NEGRO, anchor="mm")
    for k, l in enumerate(lin):
        d.text((160, h / 2 + (k - (len(lin) - 1) / 2) * 56), l, font=f_t, fill=tc, anchor="lm")
    return im


def quiz_frames(D):
    h1 = texto_centrado(["¿Qué número te avisa antes", "que vas a vender menos?"], fuente(800, 62), BLANCO)
    T_A, T_B, T_CUENTA, T_REV, T_FIN = 1.4, 2.0, 3.0, 6.0, 10.2
    X = 110
    for i in range(int(D * FPS)):
        t = i / FPS
        c = capa()
        d = ImageDraw.Draw(c)
        fin = 1 - ease(prog(t, T_FIN, 0.4))
        pegar(c, h1, 0, 270, ease(prog(t, 0.1, 0.4)))
        rev = t >= T_REV
        oa = opcion("A", "Lo que facturaste este mes.", -1 if rev else 0)
        ob = opcion("B", "Los presupuestos nuevos de esta semana.", 1 if rev else 0)
        pegar(c, oa, X + (1 - ease(prog(t, T_A, 0.35))) * -40, 520, ease(prog(t, T_A, 0.35)) * fin)
        esc = pop(prog(t, T_REV, 0.35)) if rev else 1
        if rev and esc != 1:
            ob = ob.resize((int(ob.width * (0.94 + 0.06 * esc)), int(ob.height * (0.94 + 0.06 * esc))), Image.LANCZOS)
        pegar(c, ob, (W - ob.width) / 2 + (1 - ease(prog(t, T_B, 0.35))) * 40, 520 + 200 - (ob.height - 150) / 2,
              ease(prog(t, T_B, 0.35)) * fin)
        # cuenta regresiva: "Pensalo" + 3, 2, 1 con un aro que se cierra
        if T_CUENTA <= t < T_REV:
            n = 3 - int(t - T_CUENTA)
            fr = (t - T_CUENTA) % 1
            cx, cy, r = W / 2, 1110, 78
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 251, 232, 60), width=10)
            d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * (1 - fr), fill=LIMA, width=10)
            d.text((cx, cy), str(n), font=fuente(800, 84), fill=BLANCO, anchor="mm")
            pegar(c, texto_centrado(["Pensalo antes de que aparezca."], fuente(500, 34), GRIS, sombra=False), 0, 1210, 1)
        if rev:
            r1 = texto_centrado(["La facturación te cuenta lo que ya pasó."], fuente(700, 42), BLANCO)
            r2 = texto_centrado(["Los presupuestos nuevos,", "lo que viene."], serif(96), LIMA)
            pegar(c, r1, 0, 1000, ease(prog(t, T_REV + 0.6, 0.4)) * fin)
            pegar(c, r2, 0, 1070, ease(prog(t, T_REV + 1.4, 0.4)) * fin)
        if t >= T_FIN:
            p1 = texto_centrado(["Si esta semana entran", "menos pedidos,"], fuente(800, 68), BLANCO)
            p2 = texto_centrado(["no esperes a fin", "de mes para verlo."], serif(116), LIMA)
            pegar(c, p1, 0, 620, ease(prog(t, T_FIN + 0.3, 0.4)))
            pegar(c, p2, 0, 800, ease(prog(t, T_FIN + 0.9, 0.4)))
            lg = logo()
            pegar(c, lg, (W - lg.width) / 2, 1150, ease(prog(t, T_FIN + 1.8, 0.5)))
        yield c


# ---------------------------------------------------------------- 6. NOTIFICACIONES
def noti(icono, col, titulo, texto, ancho=900):
    f_t, f_x, f_h = fuente(700, 36), fuente(500, 34), fuente(500, 28)
    lin = wrap(texto, f_x, ancho - 190)
    h = 92 + len(lin) * 44
    im = Image.new("RGBA", (ancho, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, ancho - 1, h - 1], 38, fill=(58, 54, 52, 232))
    d.ellipse([28, 28, 100, 100], fill=col)
    d.text((64, 64), icono, font=fuente(800, 36), fill=NEGRO, anchor="mm")
    d.text((128, 46), titulo, font=f_t, fill=BLANCO, anchor="lm")
    d.text((ancho - 34, 46), "ahora", font=f_h, fill=GRIS, anchor="rm")
    for k, l in enumerate(lin):
        d.text((128, 92 + k * 44), l, font=f_x, fill=(225, 220, 212), anchor="lm")
    return im


def notis_frames(D):
    seq = [
        (1.2, "V", LIMA, "Tu mejor vendedor", "¿Tenés 5 minutos? Tengo que contarte algo."),
        (3.0, "C", CREMA, "Cliente", "Hola, ¿quién me atiende ahora?"),
        (4.1, "C", CREMA, "Cliente", "Yo siempre hablaba con él. ¿Sigue lo que habíamos acordado?"),
        (5.2, "C", CREMA, "Cliente", "¿Me pasás el precio que me había dado?"),
        (6.3, "E", BLANCO, "Equipo", "¿Alguien sabe qué le había ofrecido a este cliente?"),
    ]
    cards = [noti(*s[1:]) for s in seq]
    T_FIN = 8.3
    for i in range(int(D * FPS)):
        t = i / FPS
        c = capa()
        fin = 1 - ease(prog(t, T_FIN, 0.5))
        reloj = texto_centrado(["8:12"], fuente(800, 170), BLANCO, sombra=False)
        dia = texto_centrado(["Lunes"], fuente(500, 40), BLANCO, sombra=False)
        pegar(c, dia, 0, 250, ease(prog(t, 0.1, 0.4)) * fin)
        pegar(c, reloj, 0, 290, ease(prog(t, 0.1, 0.4)) * fin)
        # la más nueva arriba; las demás bajan
        y = 560
        vis = [k for k, s in enumerate(seq) if t >= s[0]]
        for k in reversed(vis):
            e = ease(prog(t, seq[k][0], 0.35))
            card = cards[k]
            pegar(c, card, (W - card.width) / 2, y - (1 - e) * 60, e * fin)
            y += (card.height + 18) * e
        if t >= T_FIN:
            p1 = texto_centrado(["Si tus clientes", "son de tu vendedor,"], fuente(800, 70), BLANCO)
            p2 = texto_centrado(["no son tuyos."], serif(150), LIMA)
            p3 = texto_centrado(["Cada cliente, cada precio y cada acuerdo,", "anotados en un solo lugar."], fuente(700, 40), BLANCO)
            pegar(c, p1, 0, 620, ease(prog(t, T_FIN + 0.4, 0.4)))
            pegar(c, p2, 0, 800, ease(prog(t, T_FIN + 1.0, 0.4)))
            pegar(c, p3, 0, 1010, ease(prog(t, T_FIN + 2.0, 0.4)))
            lg = logo()
            pegar(c, lg, (W - lg.width) / 2, 1210, ease(prog(t, T_FIN + 2.7, 0.5)))
        yield c


FORMATOS = {
    "chat": dict(gen=chat_frames, dur=13.6, broll=("S08", 0.0, 5.9), oscuro=0.62),
    "cuenta": dict(gen=cuenta_frames, dur=13.6, broll=("J709", 0.4, 8.2), oscuro=0.58),
    "checklist": dict(gen=checklist_frames, dur=14.4, broll=("S11", 0.5, 9.0), oscuro=0.60),
    "cuenta2": dict(gen=cuenta2_frames, dur=14.4, broll=("J709", 0.4, 8.2), oscuro=0.62),
    "vs": dict(gen=vs_frames, dur=13.6, broll=("S10", 0.9, 8.6), oscuro=0.64),
    "quiz": dict(gen=quiz_frames, dur=14.2, broll=("J703", 0.0, 4.6), oscuro=0.62),
    "notis": dict(gen=notis_frames, dur=13.8, broll=("V18", 0.3, 5.8), oscuro=0.55),
}


def ids():
    return {x["cod"]: x["id"] for x in json.load(open(f"{WAU}/catalogo/codigos.json"))}


def build(nombre):
    cfg = FORMATOS[nombre]
    T = f"{TMP}/{nombre}"
    os.makedirs(T, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    D = cfg["dur"]
    cod, a, b = cfg["broll"]
    fondo = f"{T}/fondo.mp4"
    # plano real, en cámara lenta, desenfocado y oscurecido; se repite si hace falta
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", f"{RAW}/{ids()[cod]}.mov", "-an",
                    "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setpts=1.7*PTS,fps={FPS},"
                           f"boxblur=18:2,eq=brightness=-0.08:saturation=0.8,format=yuv420p",
                    "-c:v", "libx264", "-crf", "18", "-preset", "fast", f"{T}/base.mp4"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", f"{T}/base.mp4", "-t", str(D),
                    "-c:v", "libx264", "-crf", "18", "-preset", "fast", fondo], check=True)
    out = f"{OUT}/wau-{nombre}.mp4"
    fc = (f"[0:v]drawbox=x=0:y=0:w=iw:h=ih:color=black@{cfg['oscuro']}:t=fill[bg];"
          f"[bg][1:v]overlay=0:0:format=auto,fade=t=in:st=0:d=0.25,fade=t=out:st={D - 0.4}:d=0.4,format=yuv420p[v];"
          f"[2:a]atrim=0:{D},asetpts=PTS-STARTPTS,volume=-4dB,afade=t=in:d=0.3,afade=t=out:st={D - 1.2}:d=1.2,aresample=48000[a]")
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", fondo,
                          "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", MUSICA, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", str(D),
                          "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
                          "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    if hasattr(chat_frames, "_sc"):
        del chat_frames._sc
    for fr in cfg["gen"](D):
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    assert p.wait() == 0
    print("ok", nombre, D, "s ->", out)


if __name__ == "__main__":
    for n in (sys.argv[1:] or list(FORMATOS)):
        build(n)
