# Plenty · Reels v2 (estilo carruseles de fiestas): texto animado, formatos noticiero/comunicado/lista,
# fotos reales del Drive, SFX y música de ElevenLabs. Uso: python3 build2.py specs2.json [slug ...]
import subprocess, os, json, sys, math, re, hashlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1080, 1920, 30
B = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(B, '..')
IMG = os.environ.get('PLENTY_IMG', '/tmp/claude-0/s/593207839147/scratchpad/drive/img/')
CSV = os.path.join(P, '..', 'catalogo', 'indice-drive.csv'); LOGO = os.path.join(P, '..', 'logo-plenty-mask.png')
FD = os.path.join(B, 'fonts') + '/'; OUT = os.path.join(B, 'videos'); TMP = '/tmp/claude-0/plenty-v2/'
NAVY = (9, 45, 71); CORAL = (240, 112, 86); CEL = (111, 179, 224); CREMA = (244, 236, 224); ROJO = (217, 45, 32)
BLANCO = (255, 255, 255); NEGRO = (8, 8, 10); GRIS = (150, 150, 155)
BGS = {'navy': NAVY, 'coral': CORAL, 'crema': CREMA, 'negro': NEGRO}
_fc = {}
def fnt(n, s):
    k = (n, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(FD + {'anton': 'Anton.ttf', 'p4': 'Poppins-400Regular.ttf', 'p6': 'Poppins-600SemiBold.ttf', 'p7': 'Poppins-700Bold.ttf', 'p8': 'Poppins-800ExtraBold.ttf'}[n], s)
    return _fc[k]
EMO = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
TEXT_BOXES = []  # (x0,y0,x1,y1) de cada texto dibujado: se controla la zona segura

def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def foto(n):
    p = f'{IMG}{n:03d}.jpg'
    if not os.path.exists(p):
        import csv
        row = [r for r in csv.DictReader(open(CSV)) if int(r['n']) == n][0]
        os.makedirs(IMG, exist_ok=True)
        subprocess.run(['curl', '-sL', '-o', p, 'https://drive.usercontent.google.com/download?id=' + row['link'].split('/d/')[1].split('/')[0] + '&export=download'], check=True)
    return Image.open(p).convert('RGB')
_fotos = {}
def F(n):
    if n not in _fotos: _fotos[n] = Image.open(os.path.join(B, n)).convert('RGB') if isinstance(n, str) else foto(n)
    return _fotos[n]

def caja(src, w, h, z=1.0, f=(0.5, 0.5)):
    SW, SH = src.size; r = w / h
    cw, ch = (SW, SW / r) if SW / SH < r else (SH * r, SH)
    cw /= z; ch /= z
    cx = min(max(f[0] * SW, cw / 2), SW - cw / 2); cy = min(max(f[1] * SH, ch / 2), SH - ch / 2)
    return (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
def cover(src, w, h, z=1.0, f=(0.5, 0.5)):
    return src.crop(caja(src, w, h, z, f)).resize((w, h), Image.BILINEAR)

def tokens(txt):
    """'HOLA *MUNDO LINDO*' -> [(palabra, resaltada)]"""
    out, hi = [], False
    for part in re.split(r'(\*)', txt):
        if part == '*': hi = not hi; continue
        out += [(w, hi) for w in part.split()]
    return out

def layout(txt, font, maxw):
    lines, cur = [], []
    for w, hi in tokens(txt):
        test = ' '.join(x for x, _ in cur + [(w, hi)])
        if cur and font.getlength(test) > maxw: lines.append(cur); cur = []
        cur.append((w, hi))
    return lines + [cur] if cur else lines

def titular(im, txt, x, y, size, maxw, t, color=BLANCO, hicol=CORAL, rate=0.07, font='anton', lh=1.08, center=False):
    """Palabras que entran de a una (sube + aparece). Devuelve y final."""
    f = fnt(font, size); d = ImageDraw.Draw(im); k = 0; yy = y
    for line in layout(txt, f, maxw):
        lw = f.getlength(' '.join(w for w, _ in line)); xx = (W - lw) / 2 if center else x
        for w, hi in line:
            p = ease((t - k * rate) / 0.18)
            if p > 0:
                lay = Image.new('RGBA', (int(f.getlength(w)) + 20, int(size * 1.4)), (0, 0, 0, 0))
                ImageDraw.Draw(lay).text((0, 0), w, font=f, fill=(hicol if hi else color) + (int(255 * p),))
                im.alpha_composite(lay, (int(xx), int(yy + (1 - p) * 40)))
            TEXT_BOXES.append((xx, yy, xx + f.getlength(w), yy + size * 1.15))
            xx += f.getlength(w + ' '); k += 1
        yy += size * lh
    return yy

def tipeo(im, lines, x, y, size, t, cps=38, color=BLANCO, font='p6', lh=1.3, maxw=900):
    f = fnt(font, size); d = ImageDraw.Draw(im); shown = t * cps; yy = y
    for ln in lines:
        for sub in [' '.join(w for w, _ in l) for l in layout(ln, f, maxw)]:
            n = int(max(0, min(len(sub), shown))); shown -= len(sub)
            if n: d.text((x, yy), sub[:n], font=f, fill=color)
            TEXT_BOXES.append((x, yy, x + f.getlength(sub), yy + size * 1.2)); yy += size * lh
        shown -= 6  # pausa entre líneas
    return yy

def logo(w):
    lg = Image.open(LOGO); lg = lg.crop(lg.getbbox()); return lg.resize((w, round(w * lg.height / lg.width)), Image.LANCZOS)
LG_S = None
LG_D = None
def cabecera(im, oscuro=False):
    global LG_S, LG_D
    if oscuro:
        if LG_D is None:
            l = Image.open(os.path.join(P, '..', 'logo-plenty.png')); l = l.crop(l.getbbox()); LG_D = l.resize((150, round(150 * l.height / l.width)), Image.LANCZOS)
        im.alpha_composite(LG_D, (70, 250)); return
    LG_S = LG_S or logo(150); im.alpha_composite(LG_S, (70, 250))
def pie(im, col=BLANCO):
    d = ImageDraw.Draw(im); f = fnt('p6', 26); d.text((70, 1390), 'Fábrica de colchones desde 1975', font=f, fill=col + (230,))

def sello(im, txt, t, col=CORAL, y=1000, size=130):
    if t < 0: return
    p = ease(t / 0.16); sc = 2.2 - 1.2 * p
    f = fnt('anton', size); tw = f.getlength(txt); hh = int(size * 1.77)
    lay = Image.new('RGBA', (int(tw + 120), hh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([8, 8, lay.width - 8, hh - 8], 18, outline=col + (255,), width=12)
    d.text((60, int(size * 0.2)), txt, font=f, fill=col + (255,))
    lay = lay.rotate(-9, expand=True, resample=Image.BICUBIC)
    lay = lay.resize((int(lay.width * sc), int(lay.height * sc)), Image.BICUBIC)
    a = lay.split()[3].point(lambda v: int(v * min(1, p * 1.5))); lay.putalpha(a)
    im.alpha_composite(lay, (int(W / 2 - lay.width / 2), int(y - lay.height / 2)))
    TEXT_BOXES.append((W / 2 - tw / 2, y - hh * 0.45, W / 2 + tw / 2, y + hh * 0.45))

# ---------- escenas ----------
def esc_negro(s, t):
    im = Image.new('RGBA', (W, H), NEGRO + (255,)); d = ImageDraw.Draw(im); y = s.get('y', 620)
    if s.get('label'): d.text((90, y - 80), s['label'], font=fnt('p4', 32), fill=GRIS); TEXT_BOXES.append((90, y - 80, 500, y - 40))
    y = tipeo(im, s['lines'], 90, y, s.get('size', 70), t, font='p6')
    if s.get('sub') and t > s.get('sub_t', 1.6): d.text((90, y + 30), s['sub'], font=fnt('p4', 36), fill=GRIS); TEXT_BOXES.append((90, y + 30, 700, y + 80))
    if s.get('logo') and t > 0.8: im.alpha_composite(logo(330), (90, int(y + 60)))
    return im

def fondo_foto(im, s, t, y0, y1, z0=1.0, z1=1.12):
    d = s['d']; z = z0 + (z1 - z0) * (t / d)
    ph = cover(F(s['foto']), W, y1 - y0, z, s.get('f', (0.5, 0.55)))
    if s.get('shake') and s['shake'][0] <= t <= s['shake'][1]:
        dx, dy = int(14 * math.sin(t * 90)), int(10 * math.cos(t * 70))
    else: dx = dy = 0
    im.paste(ph, (dx, y0 + dy))

def esc_titulo(s, t):
    bg = BGS[s.get('bg', 'navy')]; im = Image.new('RGBA', (W, H), bg + (255,))
    claro = s.get('bg') == 'crema'; txt = NAVY if claro else BLANCO
    if s.get('foto'):
        fy = s.get('foto_y', 1020); fondo_foto(im, s, t, fy, H)
        # degradé para que la foto se funda con el fondo
        g = Image.new('RGBA', (W, 160), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        for i in range(160): gd.line([(0, i), (W, i)], fill=bg + (int(255 * (1 - i / 160)),))
        im.alpha_composite(g, (0, fy))
    cabecera(im, claro); d = ImageDraw.Draw(im)
    y = s.get('y', 400 if s.get('foto') else 560)
    if s.get('kicker'):
        kc = CORAL if s.get('bg') in ('navy', 'crema', None) else NAVY
        d.text((70, y), s['kicker'], font=fnt('p7', 32), fill=kc); TEXT_BOXES.append((70, y, 70 + fnt('p7', 32).getlength(s['kicker']), y + 40)); y += 60
    hic = NAVY if s.get('bg') == 'coral' else CORAL
    y = titular(im, s['title'], 70, y, s.get('size', 118), s.get('maxw', 940), t, color=txt, hicol=hic)
    if s.get('sub') and t > s.get('sub_t', 0.6):
        f = fnt('p6', s.get('sub_size', 40))
        for l in layout(s['sub'], f, 800):
            tx = ' '.join(w for w, _ in l); d.text((70, y + 22), tx, font=f, fill=txt); TEXT_BOXES.append((70, y + 22, 70 + f.getlength(tx), y + 70)); y += s.get('sub_size', 40) * 1.3
    if s.get('nota'):
        f = fnt('p4', 26); d.text((70, y + 40), s['nota'], font=f, fill=(txt + (200,))); TEXT_BOXES.append((70, y + 40, 70 + f.getlength(s['nota']), y + 75))
    if s.get('emoji'):
        p = ease(t / 0.3); sz = int(s.get('emoji_size', 300) * (0.5 + 0.5 * p) * (1 + 0.04 * math.sin(t * 9)))
        e = Image.new('RGBA', (160, 160), (0, 0, 0, 0)); ImageDraw.Draw(e).text((0, 0), s['emoji'], font=EMO, embedded_color=True)
        e = e.crop(e.getbbox()).resize((sz, sz)); im.alpha_composite(e, (int(W / 2 - sz / 2), int(s.get('emoji_y', 1000) - sz / 2)))
    if s.get('sello'):
        sl = s['sello']; sello(im, sl[0], t - sl[1], col=ROJO if s.get('sello_rojo') else CORAL, y=sl[2] if len(sl) > 2 else 1000, size=s.get('sello_size', 130))
    if s.get('pie', True): pie(im, txt if not s.get('foto') else BLANCO)
    return im

def esc_noticia(s, t):
    im = Image.new('RGBA', (W, H), NAVY + (255,)); fondo_foto(im, s, t, 0, H, 1.05, 1.18)
    d = ImageDraw.Draw(im); cabecera(im)
    f = fnt('p8', 34); lab = 'ÚLTIMO MOMENTO'; lw = f.getlength(lab)
    d.rectangle([70, 340, 70 + lw + 40, 400], fill=ROJO); d.text((90, 346), lab, font=f, fill=BLANCO); TEXT_BOXES.append((70, 340, 110 + lw, 400))
    if int(t * 2) % 2 == 0: d.ellipse([700, 358, 722, 380], fill=ROJO)
    d.text((734, 348), 'EN VIVO', font=fnt('p8', 30), fill=BLANCO); TEXT_BOXES.append((700, 348, 880, 390))
    # bloque titular
    top = 1010; d.rectangle([0, top, W, 1335], fill=NAVY + (240,)); d.rectangle([0, top, W, top + 8], fill=ROJO)
    y = titular(im, s['title'], 70, top + 40, s.get('size', 84), 800, t, rate=0.05)
    if s.get('sub'):
        f2 = fnt('p6', 34)
        for l in layout(s['sub'], f2, 800):
            tx = ' '.join(w for w, _ in l); d.text((70, y + 6), tx, font=f2, fill=BLANCO); TEXT_BOXES.append((70, y + 6, 70 + f2.getlength(tx), y + 50)); y += 46
    # zócalo con ticker
    d.rectangle([0, 1335, W, 1400], fill=ROJO); d.rectangle([0, 1335, 300, 1400], fill=NAVY)
    d.text((24, 1349), 'PLENTY NOTICIAS', font=fnt('p8', 28), fill=BLANCO)
    tk = '   ·   '.join(['Fábrica de colchones desde 1975', s.get('ticker', 'Mirá los 16 modelos en la web')] * 3)
    lay = Image.new('RGBA', (W - 300, 65), ROJO + (255,)); ImageDraw.Draw(lay).text((int(20 - (t + s.get('t0', 0)) * 160) % 1200 - 1200 + 20, 14), tk * 2, font=fnt('p6', 28), fill=BLANCO)
    im.alpha_composite(lay, (300, 1335)); TEXT_BOXES.append((0, 1335, 850, 1400))
    return im

def esc_lista(s, t):
    bg = BGS[s.get('bg', 'crema')]; im = Image.new('RGBA', (W, H), bg + (255,)); cabecera(im, s.get('bg', 'crema') == 'crema')
    claro = s.get('bg', 'crema') == 'crema'; txt = NAVY if claro else BLANCO
    if claro: im.alpha_composite(logo(150).point(lambda v: v), (70, 250)) if False else None
    d = ImageDraw.Draw(im); y = s.get('y', 400)
    if s.get('kicker'): d.text((70, y), s['kicker'], font=fnt('p7', 32), fill=CORAL); y += 60
    y = titular(im, s['title'], 70, y, s.get('size', 100), 940, t, color=txt) + 30
    cols = [CORAL, CEL, CORAL, CEL, CORAL]
    for i, it in enumerate(s['items']):
        p = ease((t - s.get('t_items', 0.8) - i * s.get('gap', 0.9)) / 0.2)
        if p <= 0: break
        f = fnt('p7', 44); tw = f.getlength(it); bw = min(860, tw + 150)
        lay = Image.new('RGBA', (int(bw), 100), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.rounded_rectangle([0, 0, bw - 1, 99], 50, fill=(NAVY if claro else BLANCO) + (255,))
        ld.ellipse([16, 18, 80, 82], fill=cols[i] + (255,)); ld.text((48, 50), str(i + 1), font=fnt('p8', 36), fill=BLANCO, anchor='mm')
        ld.text((104, 50), it, font=f, fill=(BLANCO if claro else NAVY), anchor='lm')
        lay.putalpha(lay.split()[3].point(lambda v: int(v * p)))
        im.alpha_composite(lay, (int(70 - (1 - p) * 120), int(y))); TEXT_BOXES.append((70, y, 70 + bw, y + 100)); y += 125
    if s.get('sello'): sello(im, s['sello'][0], t - s['sello'][1], y=s['sello'][2] if len(s['sello']) > 2 else 1250)
    pie(im, txt); return im

def esc_contador(s, t):
    bg = BGS[s.get('bg', 'navy')]; im = Image.new('RGBA', (W, H), bg + (255,)); cabecera(im, s.get('bg') == 'crema'); d = ImageDraw.Draw(im)
    txt = NAVY if s.get('bg') == 'crema' else BLANCO; num_c = NAVY if s.get('bg') == 'coral' else CORAL
    d.text((W / 2, 520), s['label'], font=fnt('p7', 46), fill=txt, anchor='mm'); TEXT_BOXES.append((200, 490, 880, 550))
    p = ease(t / (s['d'] * 0.65)); v = s['de'] + (s['a'] - s['de']) * p
    if s.get('azar') and p < 1: v = (int(t * 37) % s['a']) + 1
    s_num = s.get('fmt', '{}').format(f"{int(round(v)):,}".replace(',', '.'))
    if s.get('final') and p >= 1: s_num = s['final']
    fs = s.get('size', 300); f = fnt('anton', fs)
    while f.getlength(s_num) > 940: fs -= 10; f = fnt('anton', fs)
    d.text((W / 2, 820), s_num, font=f, fill=num_c, anchor='mm'); TEXT_BOXES.append((W / 2 - f.getlength(s_num) / 2, 820 - fs / 2, W / 2 + f.getlength(s_num) / 2, 820 + fs / 2))
    if s.get('sub') and p >= 1: d.text((W / 2, 1080), s['sub'], font=fnt('p6', 44), fill=txt, anchor='mm'); TEXT_BOXES.append((150, 1050, 930, 1110))
    pie(im, txt); return im

def esc_dicc(s, t):
    im = Image.new('RGBA', (W, H), CREMA + (255,)); cabecera(im, True); d = ImageDraw.Draw(im)
    d.text((70, 330), 'DICCIONARIO PLENTY', font=fnt('p7', 32), fill=CORAL); TEXT_BOXES.append((70, 330, 450, 370))
    y = titular(im, s['palabra'], 70, 400, s.get('size', 140), 940, t, color=NAVY)
    d.text((70, y + 10), s.get('clase', '(sust.)'), font=fnt('p4', 40), fill=GRIS); TEXT_BOXES.append((70, y + 10, 300, y + 60))
    d.line([(70, y + 90), (1010, y + 90)], fill=NAVY, width=3)
    y = tipeo(im, [s['def']], 70, y + 130, 52, t - 0.5, cps=45, color=NAVY, font='p6', maxw=900)
    if t > s['d'] - 1.6: d.text((70, y + 30), '— Ficha de plenty.com.ar', font=fnt('p4', 32), fill=GRIS); TEXT_BOXES.append((70, y + 30, 500, y + 70))
    if s.get('foto'):
        ph = cover(F(s['foto']), 940, 290, 1.0 + 0.08 * t / s['d']); m = Image.new('L', ph.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, 939, 289], 30, fill=255)
        im.paste(ph, (70, 1090), m)
    return im

def esc_starter(s, t):
    im = Image.new('RGBA', (W, H), BLANCO + (255,)); d = ImageDraw.Draw(im)
    titular(im, s['title'], 0, 330, 120, 940, t, color=NEGRO, center=True)
    d.text((W / 2, 500), s['sub'], font=fnt('p7', 36), fill=CORAL, anchor='mm'); TEXT_BOXES.append((250, 480, 830, 520))
    for i, (lbl, emo, ph) in enumerate(s['items']):
        p = ease((t - 0.7 - i * s.get('gap', 0.55)) / 0.18)
        if p <= 0: continue
        cx = 250 + (i % 2) * 440; cy = 650 + (i // 2) * 270
        sz = int(150 * (0.6 + 0.4 * p))
        if ph:
            pic = F(ph); pic = pic.crop((150, 600, 2350, 1900)).resize((240, 142)); im.paste(pic, (int(cx - 120), int(cy - 90)))
        else:
            e = Image.new('RGBA', (160, 160), (0, 0, 0, 0)); ImageDraw.Draw(e).text((0, 0), emo, font=EMO, embedded_color=True)
            e = e.crop(e.getbbox()).resize((sz, sz)); im.alpha_composite(e, (int(cx - sz / 2), int(cy - 100)))
        f = fnt('p6', 30)
        for j, l in enumerate(layout(f'{i+1}. {lbl}', f, 380)):
            tx = ' '.join(w for w, _ in l); d.text((cx, cy + 85 + j * 38), tx, font=f, fill=(CORAL if ph else NEGRO), anchor='mm')
            TEXT_BOXES.append((cx - f.getlength(tx) / 2, cy + 70 + j * 38, cx + f.getlength(tx) / 2, cy + 105 + j * 38))
    d.text((W / 2, 1400), 'FÁBRICA DE COLCHONES DESDE 1975', font=fnt('p7', 26), fill=NAVY, anchor='mm')
    return im

def esc_final(s, t):
    im = Image.new('RGBA', (W, H), NAVY + (255,)); d = ImageDraw.Draw(im)
    lg = logo(600); im.alpha_composite(lg, ((W - 600) // 2, 640))
    d.text((W / 2, 900), 'Fábrica de colchones desde 1975', font=fnt('p6', 42), fill=CEL, anchor='mm')
    f = fnt('p7', 40); tx = s.get('cta', 'Entrá a la web · link en bio'); bw = f.getlength(tx) + 100
    pp = ease((t - 0.2) / 0.25); sc = 0.85 + 0.15 * pp
    d.rounded_rectangle([W / 2 - bw / 2 * sc, 1010, W / 2 + bw / 2 * sc, 1010 + 100 * sc], 50, fill=CORAL)
    if pp > 0.5: d.text((W / 2, 1010 + 50 * sc), tx, font=f, fill=BLANCO, anchor='mm')
    return im

def esc_memoriam(s, t):
    im = Image.new('RGBA', (W, H), NEGRO + (255,)); d = ImageDraw.Draw(im)
    d.text((W / 2, 300), 'EN MEMORIA DE', font=fnt('p4', 34), fill=GRIS, anchor='mm'); TEXT_BOXES.append((380, 280, 700, 320))
    # retrato en blanco y negro con marco
    fw, fh = 760, 520; x0, y0 = (W - fw) // 2, 370
    ph = cover(F(s['foto']), fw, fh, 1.0 + 0.06 * t / s['d'], s.get('f', (0.5, 0.5))).convert('L').convert('RGB')
    d.rectangle([x0 - 34, y0 - 34, x0 + fw + 34, y0 + fh + 34], fill=(70, 60, 45)); d.rectangle([x0 - 22, y0 - 22, x0 + fw + 22, y0 + fh + 22], fill=(200, 185, 150))
    d.rectangle([x0 - 10, y0 - 10, x0 + fw + 10, y0 + fh + 10], fill=(25, 22, 18)); im.paste(ph, (x0, y0))
    # cinta negra de luto en la esquina
    d.polygon([(x0 + fw - 90, y0 - 34), (x0 + fw + 34, y0 - 34), (x0 + fw + 34, y0 + 90)], fill=NEGRO)
    y = titular(im, s['nombre'], 0, 960, s.get('size', 72), 660, t, color=BLANCO, rate=0.05, center=True, lh=1.2) + 25
    if t > 0.5: d.text((W / 2, y + 30), s['fechas'], font=fnt('p6', 40), fill=GRIS, anchor='mm'); TEXT_BOXES.append((300, y + 5, 780, y + 55))
    if t > 1.0:
        f = fnt('p4', 38)
        for j, l in enumerate(layout(s['epitafio'], f, 660)):
            tx = ' '.join(w for w, _ in l); d.text((W / 2, y + 100 + j * 50), tx, font=f, fill=(220, 220, 220), anchor='mm')
            TEXT_BOXES.append((W / 2 - f.getlength(tx) / 2, y + 75 + j * 50, W / 2 + f.getlength(tx) / 2, y + 125 + j * 50))
    return im

def esc_lupa(s, t):
    """Foto a pantalla completa que se acerca a un punto y lo marca con un círculo."""
    im = Image.new('RGBA', (W, H), NEGRO + (255,)); src = F(s['foto'])
    z = s.get('z0', 1.0) + (s.get('z1', 1.6) - s.get('z0', 1.0)) * ease(t / (s['d'] * 0.7))
    bx = caja(src, W, H, z, s['punto']); im.paste(src.crop(bx).resize((W, H), Image.BILINEAR), (0, 0))
    px = (s['punto'][0] * src.width - bx[0]) / (bx[2] - bx[0]) * W; py = (s['punto'][1] * src.height - bx[1]) / (bx[3] - bx[1]) * H
    g = Image.new('RGBA', (W, 700), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    for i in range(700): gd.line([(0, i), (W, i)], fill=(0, 0, 0, int(200 * (1 - i / 700))))
    im.alpha_composite(g, (0, 0)); d = ImageDraw.Draw(im)
    if t > s.get('t_circ', 0.4):
        p = ease((t - s.get('t_circ', 0.4)) / 0.3); r = s.get('r', 110) * (1.6 - 0.6 * p) * (1 + 0.05 * math.sin(t * 8))
        d.ellipse([px - r, py - r, px + r, py + r], outline=CORAL, width=12)
    cabecera(im)
    y = 400
    if s.get('kicker'): d.text((70, y), s['kicker'], font=fnt('p7', 32), fill=CORAL); TEXT_BOXES.append((70, y, 600, y + 40)); y += 60
    titular(im, s['title'], 70, y, s.get('size', 110), 940, t)
    return im

ESC = {'memoriam': esc_memoriam, 'lupa': esc_lupa, 'negro': esc_negro, 'titulo': esc_titulo, 'noticia': esc_noticia, 'lista': esc_lista, 'contador': esc_contador,
       'dicc': esc_dicc, 'starter': esc_starter, 'final': esc_final}

def vo_file(voz, texto):
    os.makedirs(os.path.join(B, 'vo'), exist_ok=True)
    h = hashlib.md5((voz + texto).encode()).hexdigest()[:10]; f = os.path.join(B, 'vo', f'{h}.mp3')
    if not os.path.exists(f):
        subprocess.run(['curl', '-s', '-m', '90', '-X', 'POST', f'https://api.elevenlabs.io/v1/text-to-speech/{voz}?output_format=mp3_44100_128', '-H', 'xi-api-key: dummy',
                        '-H', 'Content-Type: application/json', '-d', json.dumps({'text': texto, 'model_id': 'eleven_multilingual_v2', 'voice_settings': {'stability': 0.45, 'similarity_boost': 0.8, 'style': 0.35}}), '-o', f], check=True)
    return f

def build(spec):
    slug = spec['slug']; T = TMP + slug + '/'; os.makedirs(T, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    escenas = spec['escenas'] + [{'tipo': 'final', 'd': 1.6, 'cta': spec.get('cta_final', 'Entrá a la web · link en bio')}]
    dur = round(sum(s['d'] for s in escenas), 2)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-crf', '20', '-preset', 'medium', '-pix_fmt', 'yuv420p', T + 'v.mp4'], stdin=subprocess.PIPE)
    t0 = 0; sfx = []; bad = set(); last = None
    for s in escenas:
        if s.get('sfx'): sfx.append((t0 + s.get('sfx_t', 0), s['sfx'], s.get('sfx_vol', 0.8)))
        for extra in s.get('sfx_mas', []): sfx.append((t0 + extra[0], extra[1], extra[2] if len(extra) > 2 else 0.8))
        s['t0'] = t0
        for i in range(round(s['d'] * FPS)):
            TEXT_BOXES.clear()
            fr = ESC[s['tipo']](s, i / FPS)
            # en el primer cuadro de cada escena entra con un barrido corto desde la anterior
            if last is not None and i < 4 and s.get('trans', True):
                fr = Image.blend(last, fr, (i + 1) / 5)
            for (x0, y0, x1, y1) in TEXT_BOXES:
                if y0 < 228 or y1 > 1442 or x0 < 30 or x1 > 1050 or (y1 > 1000 and x1 > 880 and s['tipo'] not in ('final',)): bad.add((s['tipo'], int(x0), int(y0), int(x1), int(y1)))
            enc.stdin.write(fr.convert('RGB').tobytes())
            cur = fr
        last = cur
        t0 += s['d']
    enc.stdin.close(); enc.wait()
    # audio: música + sfx + voz
    inp = ['-stream_loop', '-1', '-i', os.path.join(P, 'musica', spec['musica'])]; fc = f"[0:a]atrim=0:{dur},volume={spec.get('mus_vol', 0.55)},afade=t=in:d=0.15,afade=t=out:st={dur-1.2}:d=1.2[m];"; mix = ['[m]']
    k = 1
    for (ts, name, vol) in sfx:
        inp += ['-i', os.path.join(B, 'sfx', name + '.mp3')]; fc += f"[{k}:a]volume={vol},adelay={int(ts*1000)}|{int(ts*1000)}[s{k}];"; mix.append(f'[s{k}]'); k += 1
    for (ts, voz, texto) in spec.get('vo', []):
        inp += ['-i', vo_file(voz, texto)]; fc += f"[{k}:a]volume=1.6,adelay={int(ts*1000)}|{int(ts*1000)}[s{k}];"; mix.append(f'[s{k}]'); k += 1
    fc += ''.join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first,atrim=0:{dur}[a]"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inp, '-filter_complex', fc, '-map', '[a]', '-ar', '48000', T + 'a.wav'], check=True)
    m = subprocess.run(['ffmpeg', '-nostats', '-i', T + 'a.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
    LN = f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
    out = f'{OUT}/plenty-{slug}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', T + 'v.mp4', '-i', T + 'a.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', LN, '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', out], check=True)
    print('ok', slug, dur, 's', os.path.getsize(out) // 1024, 'KB', '| fuera de zona:', sorted(bad)[:5] if bad else 'nada')

if __name__ == '__main__':
    specs = json.load(open(sys.argv[1])); only = sys.argv[2:]
    for s in specs:
        if not only or s['slug'] in only: build(s)
