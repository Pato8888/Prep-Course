"""Reels educativos de VAES: voz ElevenLabs con marcas de tiempo + placas de marca.

Uso:  python3 build.py specs.json [slug ...]
Necesita: ffmpeg, PIL. La voz se pide a api.elevenlabs.io (la clave la pone el proxy del entorno).
Basado en el armado de Duo0 (duo0-audio/lote1/build.py), con subtítulos sincronizados a la voz.
"""
import json, os, re, sys, base64, subprocess, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')
OUT = os.path.join(HERE, 'exportados')
CACHE = os.path.join(HERE, 'voz')
ROJO, NEGRO, GRIS_T, BLANCO = (207, 16, 45), (35, 31, 31), (110, 104, 104), (255, 255, 255)
FONDO = {'propiedades': (255, 255, 255), 'administracion': (235, 235, 235)}
LEGAL = {'propiedades': 'En líneas generales. Cada caso se revisa.',
         'administracion': 'En líneas generales. Siempre revisá tu contrato.'}
SAFE_TOP, SAFE_BOT = 250, H - 350
DEBILES = {'de', 'la', 'el', 'y', 'que', 'a', 'en', 'por', 'un', 'una', 'los', 'las', 'con', 'del', 'al',
           'se', 'te', 'tu', 'lo', 'o', 'si', 'es', 'no', 'mi', 'su', 'le', 'para', 'como', 'más', 'cuando', 'donde', 'pero', 'porque', 'muy'}


def font(w, s):
    return ImageFont.truetype(os.path.join(ASSETS, 'fonts', f'ClarityCity-{w}.ttf'), s)


# ---------- voz ----------
def voz(spec):
    os.makedirs(CACHE, exist_ok=True)
    key = f"{spec['slug']}-{spec['voice_id']}"
    js = os.path.join(CACHE, key + '.json')
    texto = ' '.join(spec['voz']) + f" |speed={spec.get('speed', 1.1)}"
    if os.path.exists(js) and json.load(open(js)).get('texto') == texto:
        d = json.load(open(js))
    else:
        body = json.dumps({'text': texto.split(' |speed=')[0], 'model_id': spec.get('model', 'eleven_multilingual_v2'),
                           'voice_settings': {'stability': 0.5, 'similarity_boost': 0.8, 'style': 0.15, 'speed': spec.get('speed', 1.1),
                                              'use_speaker_boost': True}}).encode()
        req = urllib.request.Request(
            f"https://api.elevenlabs.io/v1/text-to-speech/{spec['voice_id']}/with-timestamps?output_format=mp3_44100_128",
            data=body, headers={'Content-Type': 'application/json', 'xi-api-key': 'proxy'})
        r = json.load(urllib.request.urlopen(req, timeout=180))
        d = {'texto': texto, 'alignment': r['alignment']}
        open(os.path.join(CACHE, key + '.mp3'), 'wb').write(base64.b64decode(r['audio_base64']))
        json.dump(d, open(js, 'w'), ensure_ascii=False)
    a = d['alignment']
    palabras, cur, t0 = [], '', None
    for ch, s, e in zip(a['characters'], a['character_start_times_seconds'], a['character_end_times_seconds']):
        if ch.isspace():
            if cur: palabras.append((cur, t0, te)); cur = ''
            continue
        if not cur: t0 = s
        cur += ch; te = e
    if cur: palabras.append((cur, t0, te))
    return os.path.join(CACHE, key + '.mp3'), palabras


def norm(w):
    return re.sub(r'[^\wáéíóúñü%$]', '', w.lower())


def tiempo_de(palabras, frase, desde=0.0):
    """Momento en que empieza `frase` en la voz (después de `desde`)."""
    obj = [norm(x) for x in frase.split()]
    ws = [norm(p[0]) for p in palabras]
    for i in range(len(ws) - len(obj) + 1):
        if ws[i:i + len(obj)] == obj and palabras[i][1] >= desde - 0.01:
            return palabras[i][1]
    raise ValueError(f'No encuentro "{frase}" en la voz')


def subtitulos(palabras):
    """Grupos de 1 a 3 palabras (máx. 18 letras) que no terminan en palabra débil."""
    grupos, g = [], []
    for p in palabras:
        g.append(p)
        txt = ' '.join(x[0] for x in g)
        if p[0][-1] in '.,?!:;':
            grupos.append(g); g = []; continue
        if len(g) == 3 or len(txt) >= 18:
            corte = len(g)
            while corte > 1 and norm(g[corte - 1][0]) in DEBILES: corte -= 1
            if corte == 1 and norm(g[0][0]) in DEBILES and len(g) < 4:
                continue  # todo es palabra débil: sumar una más
            if len(' '.join(x[0] for x in g[:corte])) > 18 and corte > 1: corte -= 1
            grupos.append(g[:corte]); g = g[corte:]
    if g: grupos.append(g)
    out = []
    for k, g in enumerate(grupos):
        ini, fin = g[0][1], g[-1][2]
        if k + 1 < len(grupos): fin = max(fin, grupos[k + 1][0][1])
        out.append((' '.join(x[0] for x in g).rstrip('.,;:'), ini, fin))
    return out


# ---------- dibujo ----------
def texto_multilinea(d, xy, lineas, f, fill, anchor='mm', inter=1.15):
    x, y = xy
    for ln in lineas:
        d.text((x, y), ln, font=f, fill=fill, anchor=anchor)
        y += f.size * inter


def partir(texto, f, ancho):
    d = ImageDraw.Draw(Image.new('L', (1, 1)))
    out, cur = [], ''
    for w in texto.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= ancho: cur = t
        else: out.append(cur); cur = w
    if cur: out.append(cur)
    return out


def tarjeta_foto(path, w, h, radio=36):
    im = Image.open(path).convert('RGB')
    sc = max(w / im.width, h / im.height) * 1.12
    im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
    return im


def recorte(im, w, h, z):
    """Zoom lento: z de 0 a 1."""
    s = 1.0 - 0.10 * z
    cw, ch = int(im.width * s), int(im.height * s)
    cw, ch = max(cw, int(ch * w / h)), max(ch, int(cw * h / w))
    cw, ch = min(cw, im.width), min(ch, im.height)
    x, y = (im.width - cw) // 2, (im.height - ch) // 2
    return im.crop((x, y, x + cw, y + ch)).resize((w, h), Image.BILINEAR)


def mascara_redonda(w, h, r):
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    return m


def logo_final(t, bg):
    """3 s: logo rojo sobre blanco, entra con fundido y escala."""
    im = Image.new('RGB', (W, H), BLANCO)
    lg = Image.open(os.path.join(ASSETS, 'logo-vaes-rojo.png')).convert('RGBA')
    k = min(1.0, t / 0.6)
    ease = 1 - (1 - k) ** 3
    ancho = int(640 * (0.85 + 0.15 * ease))
    lg = lg.resize((ancho, int(lg.height * ancho / lg.width)), Image.LANCZOS)
    a = lg.split()[3].point(lambda v: int(v * ease))
    lg.putalpha(a)
    im.paste(lg, ((W - lg.width) // 2, (H - lg.height) // 2 - 40), lg)
    return im


def build(spec):
    area = spec.get('area', 'propiedades')
    bg = FONDO[area]
    mp3, palabras = voz(spec)
    dur_voz = palabras[-1][2]
    COLA = 0.8
    END_VOZ = dur_voz + COLA
    END = END_VOZ + 3.0
    subs = subtitulos(palabras)
    # eventos de pantalla
    ev = []
    for e in spec['pantalla']:
        ev.append((tiempo_de(palabras, e['en']), e))
    ev.sort(key=lambda x: x[0])
    fotos = [(tiempo_de(palabras, f['en']) if f.get('en') else 0.0, f['foto']) for f in spec['fotos']]
    fotos.sort()
    # fuentes
    F_HOOK, F_TEMA = font('Black', 78), font('Bold', 44)
    F_SUB = font('ExtraBold', 64)
    F_BIG, F_MID = font('Black', 112), font('Bold', 58)
    F_BIG2, F_BIG3 = font('Black', 92), font('Black', 76)
    F_SMALL = font('Medium', 32)
    # foto: tarjeta de 960x600 en y=560
    PX, PY, PW, PH = 60, 560, 960, 560
    mask = mascara_redonda(PW, PH, 36)
    cache_fotos = {}
    hook_lineas = partir(spec['hook'], F_HOOK, 940)
    T_HOOK = spec.get('t_hook', 3.0)
    T = os.path.join('/tmp', 'vaes-build', spec['slug']); os.makedirs(T, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    video = os.path.join(T, 'video.mp4')
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                           '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium',
                           '-pix_fmt', 'yuv420p', video], stdin=subprocess.PIPE)
    n = int(round(END * FPS))
    for fi in range(n):
        t = fi / FPS
        if t >= END_VOZ:
            ff.stdin.write(logo_final(t - END_VOZ, bg).tobytes()); continue
        im = Image.new('RGB', (W, H), bg)
        d = ImageDraw.Draw(im)
        # foto actual con zoom lento
        idx = max(i for i, (ts, _) in enumerate(fotos) if ts <= t + 1e-6)
        ts, fp = fotos[idx]
        te = fotos[idx + 1][0] if idx + 1 < len(fotos) else END_VOZ
        if fp not in cache_fotos: cache_fotos[fp] = tarjeta_foto(os.path.join(ASSETS, 'fotos', fp), PW, PH)
        z = (t - ts) / max(0.1, te - ts)
        ph = recorte(cache_fotos[fp], PW, PH, z)
        im.paste(ph, (PX, PY), mask)
        # encabezado: hook grande los primeros segundos, después el tema
        if t < T_HOOK:
            y0 = 300 + (3 - len(hook_lineas)) * 45
            texto_multilinea(d, (W / 2, y0), hook_lineas, F_HOOK, NEGRO)
        else:
            d.rounded_rectangle((W / 2 - d.textlength(spec['tema'], font=F_TEMA) / 2 - 28, 420,
                                 W / 2 + d.textlength(spec['tema'], font=F_TEMA) / 2 + 28, 500), 18, fill=ROJO)
            d.text((W / 2, 460), spec['tema'], font=F_TEMA, fill=BLANCO, anchor='mm')
        # fuente y frase legal bajo la foto
        d.text((W / 2, PY + PH + 34), spec['fuente'], font=F_SMALL, fill=GRIS_T, anchor='mm')
        d.text((W / 2, PY + PH + 72), LEGAL[area], font=F_SMALL, fill=GRIS_T, anchor='mm')
        # pantalla: último evento activo
        act = [e for (te_, e) in ev if te_ <= t]
        if act:
            e = act[-1]
            yb = 1300
            if e.get('estilo') == 'tachado':
                d.text((W / 2, yb - 30), e['texto'], font=F_BIG, fill=GRIS_T, anchor='mm')
                bb = d.textbbox((W / 2, yb - 30), e['texto'], font=F_BIG, anchor='mm')
                d.line((bb[0] - 10, (bb[1] + bb[3]) / 2, bb[2] + 10, (bb[1] + bb[3]) / 2), fill=ROJO, width=12)
                if e.get('sub'): d.text((W / 2, yb + 60), e['sub'], font=F_MID, fill=ROJO, anchor='mm')
            else:
                f = next((x for x in (F_BIG, F_BIG2, F_BIG3) if d.textlength(e['texto'], font=x) <= 960), F_MID)
                d.text((W / 2, yb - 30), e['texto'], font=f, fill=ROJO if e.get('rojo', True) else NEGRO, anchor='mm')
                if e.get('sub'): d.text((W / 2, yb + 60), e['sub'], font=F_MID, fill=NEGRO, anchor='mm')
        # subtítulos alternados: caja roja / texto negro
        for k, (txt, a, b) in enumerate(subs):
            if a <= t < b:
                y = 1480
                tw = d.textlength(txt, font=F_SUB)
                assert tw <= 980, ('subtítulo muy ancho', txt)
                if k % 2 == 0:
                    d.rounded_rectangle((W / 2 - tw / 2 - 26, y - 50, W / 2 + tw / 2 + 26, y + 46), 14, fill=ROJO)
                    d.text((W / 2, y), txt, font=F_SUB, fill=BLANCO, anchor='mm')
                else:
                    d.text((W / 2, y), txt, font=F_SUB, fill=NEGRO, anchor='mm')
                assert y + 50 <= SAFE_BOT
                break
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait()
    # audio: voz + silencio, normalizada a -14 LUFS
    out = os.path.join(OUT, f"vaes-{spec['slug']}.mp4")
    af = f"apad=whole_dur={END},loudnorm=I=-14:TP=-1.5:LRA=11"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-i', mp3, '-filter_complex', f'[1:a]{af}[a]',
                    '-map', '0:v', '-map', '[a]', '-t', str(END), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                    '-ar', '48000', '-movflags', '+faststart', out], check=True)
    print('ok', spec['slug'], round(END, 1), 's ->', out)
    return out


if __name__ == '__main__':
    specs = json.load(open(sys.argv[1]))
    solo = sys.argv[2:]
    for s in specs:
        if not solo or s['slug'] in solo: build(s)
