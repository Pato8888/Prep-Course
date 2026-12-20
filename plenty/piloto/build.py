# Plenty · arma Reels de prueba desde specs.json (fotos reales del Drive + texto + música/voz)
# Uso: python3 build.py specs.json [slug ...]
import subprocess, os, json, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1080, 1920, 30
BASE = os.path.dirname(os.path.abspath(__file__))
IMG = os.environ.get('PLENTY_IMG', '/tmp/claude-0/s/593207839147/scratchpad/drive/img/')
CSV = os.path.join(BASE, '..', 'catalogo', 'indice-drive.csv')
F = '/usr/local/share/fonts/montserrat/Montserrat-'
LOGO = os.path.join(BASE, '..', 'logo-plenty-mask.png')
OUT = os.path.join(BASE, 'videos')
TMP = '/tmp/claude-0/plenty-build/'
NAVY = (9, 45, 71); CELESTE = (156, 201, 238); BG = (255, 255, 255)
FT = {'H': (F + 'ExtraBold.ttf', 90), 'A': (F + 'ExtraBold.ttf', 90), 'h': (F + 'SemiBold.ttf', 62),
      'S': (F + 'Bold.ttf', 54), 's': (F + 'Medium.ttf', 30), 'E': (F + 'SemiBold.ttf', 40)}
FT = {k: ImageFont.truetype(p, s) for k, (p, s) in FT.items()}
MAXW = 960  # ancho máx. de texto (deja 90 px por lado y 230 libres a la derecha con el box)

def foto(n):
    p = f'{IMG}{n:03d}.jpg'
    if not os.path.exists(p):  # se baja del Drive si el contenedor se reinició
        import csv
        row = [r for r in csv.DictReader(open(CSV)) if int(r['n']) == n][0]
        fid = row['link'].split('/d/')[1].split('/')[0]
        os.makedirs(IMG, exist_ok=True)
        subprocess.run(['curl', '-sL', '-o', p, f'https://drive.usercontent.google.com/download?id={fid}&export=download'], check=True)
    return Image.open(p).convert('RGB')

def wrap(txt, f, maxw=None):
    maxw = maxw or MAXW
    words, lines, cur = txt.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if f.getlength(t) <= maxw - 70: cur = t
        else: lines.append(cur); cur = w
    return lines + [cur]

def caja(lines, y, anchor='top', alpha=238, maxw=MAXW, cx=W / 2):
    """Caja azul Plenty con texto blanco centrado. lines=[(texto, estilo)]."""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rows = []
    for txt, st in lines:
        for l in wrap(txt, FT[st], maxw): rows.append((l, st))
    hs = [FT[st].size * 1.22 for _, st in rows]; th = sum(hs)
    ws = [FT[st].getlength(t) for t, st in rows]; tw = max(ws)
    assert tw <= maxw, ('texto muy ancho', rows)
    pad = 34; bw, bh = tw + pad * 2, th + pad * 2 - 10
    top = y if anchor == 'top' else y - bh
    x0 = cx - bw / 2
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([x0 + 4, top + 8, x0 + bw + 4, top + bh + 8], 28, fill=(0, 0, 0, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d.rounded_rectangle([x0, top, x0 + bw, top + bh], 28, fill=NAVY + (alpha,))
    yy = top + pad - 4
    for (t, st), h in zip(rows, hs):
        d.text((cx, yy + h / 2), t, font=FT[st], fill=CELESTE if st == 'A' else (255, 255, 255), anchor='mm'); yy += h
    return im, (top, top + bh)

def marca_agua():
    lg = Image.open(LOGO).crop(Image.open(LOGO).getbbox()); w = 170
    lg = lg.resize((w, round(w * lg.height / lg.width)))
    a = lg.split()[3].point(lambda v: int(v * 0.4)); lg.putalpha(a)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); im.alpha_composite(lg, (70, 250)); return im

def placa_final(tag):
    im = Image.new('RGBA', (W, H), NAVY + (255,)); d = ImageDraw.Draw(im)
    lg = Image.open(LOGO); lg = lg.crop(lg.getbbox()); w = 640; lg = lg.resize((w, round(w * lg.height / lg.width)))
    im.alpha_composite(lg, ((W - w) // 2, 700))
    y = 700 + lg.height + 90
    for l in wrap(tag, FT['E']):
        d.text((W / 2, y), l, font=FT['E'], fill=CELESTE, anchor='mm'); y += 56
    d.text((W / 2, y + 40), 'plenty.com.ar', font=FT['S'], fill=(255, 255, 255), anchor='mm')
    return im

def ease(x): return 0.5 - 0.5 * math.cos(math.pi * x)

def frame_foto(src, shot, p):
    """p en [0,1]. full: recorte 9:16 con zoom. fit: foto cuadrada sobre blanco, zoom suave."""
    z0, z1 = shot.get('z', [1.0, 1.12]); z = z0 + (z1 - z0) * (ease(p) if shot.get('ease') else p)
    fx, fy = shot.get('f', [0.5, 0.5])
    S = src.width
    if shot.get('modo', 'full') == 'full':
        cw = S * 9 / 16 / z; ch = S / z
        cx = min(max(fx * S, cw / 2), S - cw / 2); cy = min(max(fy * S, ch / 2), S - ch / 2)
        if 'pan' in shot: cx = min(max((shot['pan'][0] + (shot['pan'][1] - shot['pan'][0]) * p) * S, cw / 2), S - cw / 2)
        return src.crop((cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)).resize((W, H), Image.LANCZOS)
    bg = src.crop((0, 0, 60, 60)).resize((1, 1), Image.BOX).getpixel((0, 0))
    im = Image.new('RGB', (W, H), bg); side = round(W * z)
    ph = src.resize((side, side), Image.LANCZOS)
    im.paste(ph, ((W - side) // 2, shot.get('y', 860) - (side - W) // 2)); return im

def build(spec):
    slug = spec['slug']; T = TMP + slug + '/'; os.makedirs(T, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    shots = spec['shots']; END_CARD = 1.2
    dur = round(sum(s['d'] for s in shots) + END_CARD, 2)
    # overlays con tiempos
    ov = []
    for c in spec.get('cards', []):
        im, box = caja(c['lines'], c.get('y', 420), c.get('anchor', 'top')); ov.append((c['t'][0], c['t'][1], im, box))
    subs = []
    if spec.get('vo'):
        durs = json.load(open(os.path.join(BASE, 'vo', 'duraciones.json')))[spec['vo']]
        frases = json.load(open(os.path.join(BASE, 'vo.json')))[spec['vo']]
        t = 0.3
        for fr, dd in zip(frases, durs):
            im, box = caja([(fr, 'S')], 1400, 'bottom', 225, maxw=780, cx=90 + 780 / 2)  # 230 px libres a la derecha
            subs.append((t, t + dd + 0.25, im, box)); t += dd + 0.25
    wm = marca_agua(); fin = placa_final(spec.get('tag', 'Fábrica de colchones en Córdoba desde 1975'))
    # control de zona segura y superposición
    for a, b, im, (t0, t1) in ov + subs:
        assert t0 >= 230 and t1 <= 1440, (slug, 'fuera de zona segura', t0, t1)
    for a, b, _, bx in ov:
        for c, e, _, by in subs:
            if a < e and c < b: assert bx[1] < by[0] or by[1] < bx[0], (slug, 'cartel pisa subtítulo', a, c)
    srcs = {s['n']: foto(s['n']) for s in shots}
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-crf', '19', '-preset', 'medium', '-pix_fmt', 'yuv420p', T + 'v.mp4'], stdin=subprocess.PIPE)
    t0 = 0.0; nfr = 0
    for s in shots:
        nf = round(s['d'] * FPS)
        for i in range(nf):
            t = t0 + i / FPS
            fr = frame_foto(srcs[s['n']], s, i / max(nf - 1, 1)).convert('RGBA')
            fr.alpha_composite(wm)
            for a, b, im, _ in ov + subs:
                if a <= t < b: fr.alpha_composite(im)
            enc.stdin.write(fr.convert('RGB').tobytes()); nfr += 1
        t0 += s['d']
    fb = fin.convert('RGB').tobytes()
    for i in range(round(END_CARD * FPS)): enc.stdin.write(fb)
    enc.stdin.close(); enc.wait()
    # audio
    mus = os.path.join(BASE, 'musica', spec['music'])
    if spec.get('vo'):
        n = len(subs); inp = ['-stream_loop', '-1', '-i', mus]; parts = ''
        for i in range(n):
            inp += ['-i', os.path.join(BASE, 'vo', f"{spec['vo']}_{i}.mp3")]
            parts += f"[{i+1}:a]adelay={int(subs[i][0]*1000)}|{int(subs[i][0]*1000)}[v{i}];"
        fc = parts + ''.join(f'[v{i}]' for i in range(n)) + f"amix=inputs={n}:normalize=0,loudnorm=I=-14:TP=-1.5[vo];" \
             f"[0:a]atrim=0:{dur},volume=0.13,afade=t=out:st={dur-1.5}:d=1.5[m];[vo]apad[vp];[m][vp]amix=inputs=2:normalize=0:duration=first,atrim=0:{dur}[a]"
    else:
        inp = ['-stream_loop', '-1', '-i', mus]; fc = f"[0:a]atrim=0:{dur},afade=t=in:d=0.2,afade=t=out:st={dur-1.5}:d=1.5[a]"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inp, '-filter_complex', fc, '-map', '[a]', '-ar', '48000', T + 'a.wav'], check=True)
    out = f"{OUT}/plenty-{slug}.mp4"
    m = subprocess.run(['ffmpeg', '-nostats', '-i', T + 'a.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    d = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
    P = f"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', T + 'v.mp4', '-i', T + 'a.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-af', f'loudnorm=I=-14:TP=-1.5:LRA=11:{P}:linear=true', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', out], check=True)
    print('ok', slug, dur, 's', os.path.getsize(out) // 1024, 'KB')

if __name__ == '__main__':
    specs = json.load(open(sys.argv[1])); only = sys.argv[2:]
    for s in specs:
        if not only or s['slug'] in only: build(s)
