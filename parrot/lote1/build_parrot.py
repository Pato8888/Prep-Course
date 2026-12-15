"""Arma Reels de Parrot 1080x1920 desde un spec JSON.
Base: duo0-audio/lote1/build.py, adaptado a la guía de Parrot:
sin música, voz limpia, Montserrat, subtítulos sin caja con palabra clave en lima,
zonas seguras (arriba 250, abajo 340, costados 90), cierre con logo animado, -14 LUFS.
Uso: python3 build_parrot.py specs.json [slug ...]
"""
import json, os, subprocess, sys, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
VERDE, BLANCO, LIMA = (112, 138, 70), (247, 246, 241), (237, 255, 202)
FONT = '/usr/local/share/fonts/montserrat/Montserrat-VF.ttf'
HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(HERE, '..', 'marca', 'logo', 'parrot-logo-negro-hero.png')
SAFE_T, SAFE_B, SAFE_X = 250, 340, 90


def font(size, weight=800):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_axes([weight])
    return f


def run(c):
    subprocess.run(c, check=True)


def shadow_text(im, xy, parts, f, anchor='ls'):
    """parts: [(texto, color)] dibujados uno al lado del otro con sombra suave."""
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    d = ImageDraw.Draw(im)
    x, y = xy
    for txt, col in parts:
        sd.text((x + 3, y + 4), txt, font=f, fill=(0, 0, 0, 200), anchor=anchor)
        x += d.textlength(txt, font=f)
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    im.alpha_composite(sh)
    im.alpha_composite(sh)
    x = xy[0]
    for txt, col in parts:
        d.text((x, y), txt, font=f, fill=col, anchor=anchor)
        x += d.textlength(txt, font=f)


def centered_line(im, y, words, f, keys):
    d = ImageDraw.Draw(im)
    parts = []
    for i, w in enumerate(words):
        txt = w + (' ' if i < len(words) - 1 else '')
        clean = re.sub(r'[^\wáéíóúñü]', '', w.lower())
        parts.append((txt, LIMA if clean in keys else BLANCO))
    total = sum(d.textlength(t, font=f) for t, _ in parts)
    assert total <= W - 2 * SAFE_X, ('muy ancho', words)
    shadow_text(im, ((W - total) / 2, y), parts, f)


def logo_white(width):
    lg = Image.open(LOGO).convert('RGBA')
    lg = lg.crop(lg.getbbox())
    a = lg.split()[3]
    wh = Image.new('RGBA', lg.size, BLANCO + (0,))
    wh.putalpha(a)
    return wh.resize((width, round(width * lg.height / lg.width)), Image.LANCZOS)


def chunk_words(words, maxw=3, maxchars=18):
    """Agrupa palabras en bloques cortos para subtítulos."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        txt = ' '.join(x['t'] for x in cur)
        end = w['t'][-1] in '.,?:'
        if len(cur) >= maxw or len(txt) >= maxchars or end:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def kb_frame(src, fr, to, p):
    """Cuadro Ken Burns: from/to = [cx, cy, zoom] en proporciones de la imagen."""
    iw, ih = src.size
    e = p * p * (3 - 2 * p)
    cx, cy, z = [fr[i] + (to[i] - fr[i]) * e for i in range(3)]
    cw = min(iw, ih * W / H) / z
    ch = cw * H / W
    x0 = min(max(cx * iw - cw / 2, 0), iw - cw)
    y0 = min(max(cy * ih - ch / 2, 0), ih - ch)
    return src.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


def card_frame(lines, p):
    im = Image.new('RGB', (W, H), VERDE)
    d = ImageDraw.Draw(im)
    q = min(1, p * 4)
    y = H / 2 - 60 * (len(lines) - 1) - 40 * (1 - q)
    for i, ln in enumerate(lines):
        f = font(150 if i == 0 else 64, 800 if i == 0 else 700)
        col = LIMA if i == 0 else BLANCO
        while d.textlength(ln, font=f) > W - 2 * SAFE_X:
            f = font(f.size - 6, 800)
        d.text((W / 2, y), ln, font=f, fill=col, anchor='mm')
        y += 150 if i == 0 else 84
    return im


def make_stills_base(spec, T):
    """Arma base.mov desde fotos/renders con Ken Burns + voz en off."""
    segs = spec['stills']
    END = segs[-1]['b']
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '16', '-preset', 'fast',
                            '-pix_fmt', 'yuv420p', T + 'vid.mp4'], stdin=subprocess.PIPE)
    cache = {}
    for n in range(int(round(END * FPS))):
        t = n / FPS
        sg = next(s for s in segs if s['a'] <= t < s['b'] or s is segs[-1])
        p = (t - sg['a']) / (sg['b'] - sg['a'])
        if 'card' in sg:
            fr = card_frame(sg['card'], p)
        else:
            if sg['img'] not in cache:
                cache[sg['img']] = Image.open(sg['img']).convert('RGB')
            fr = kb_frame(cache[sg['img']], sg['from'], sg['to'], p)
        enc.stdin.write(fr.tobytes())
    enc.stdin.close()
    enc.wait()
    dl = int(spec.get('voice_delay', 0.2) * 1000)
    run(['ffmpeg', '-v', 'error', '-y', '-i', T + 'vid.mp4', '-i', spec['voice'], '-filter_complex',
         f'[1:a]aresample=48000,adelay={dl}|{dl},apad[a]', '-map', '0:v', '-map', '[a]', '-t', str(END),
         '-c:v', 'copy', '-c:a', 'pcm_s16le', T + 'base.mov'])
    words = []
    for w in json.load(open(spec['words']))['transcription']:
        t = w['text'].strip()
        t = spec.get('fix', {}).get(t, t)
        words.append({'t': t, 'a': w['offsets']['from'] / 1000 + dl / 1000})
    timeline = []
    for s in segs:
        timeline.append({'a': s['a'], 'b': s['b'], 'badge': s.get('badge'), 'label': s.get('label'),
                         'nosub': 'card' in s, 'words': [w for w in words if s['a'] <= w['a'] < s['b']]})
    return timeline, END


def build(spec, T):
    os.makedirs(T, exist_ok=True)
    sp = spec.get('speed', 1.0)
    keys = set(spec.get('keywords', []))
    # 1) cortes de video + audio limpio
    parts, timeline, t0 = [], [], 0.0
    for i, seg in enumerate(spec.get('segments', [])):
        o = f'{T}seg{i:02d}.mp4'
        dur = seg['to'] - seg['ss']
        run(['ffmpeg', '-v', 'error', '-y', '-ss', str(seg['ss']), '-t', str(dur), '-i', seg['src'],
             '-vf', f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},'
                    f'unsharp=5:5:0.6,setpts=PTS/{sp},fps={FPS},format=yuv420p',
             '-af', f'atempo={sp},aresample=48000',
             '-c:v', 'libx264', '-crf', '17', '-preset', 'fast', '-c:a', 'pcm_s16le', o.replace('.mp4', '.mov')])
        parts.append(o.replace('.mp4', '.mov'))
        d_out = dur / sp
        # palabras de este corte, en tiempo de salida
        ws = []
        for w in json.load(open(seg['words']))['transcription']:
            t = w['text'].strip()
            a = w['offsets']['from'] / 1000
            if not t or a < seg['ss'] - 0.05 or a >= seg['to']:
                continue
            fx = seg.get('fix', {})
            t = fx.get(f'{t}@{a:.1f}', fx.get(t, t))
            if t:
                ws.append({'t': t, 'a': t0 + (a - seg['ss']) / sp})
        timeline.append({'a': t0, 'b': t0 + d_out, 'badge': seg.get('badge'), 'words': ws})
        t0 += d_out
    END = t0
    if 'stills' in spec:
        timeline, END = make_stills_base(spec, T)
    else:
        open(T + 'list.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts))
        run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', T + 'list.txt', '-c', 'copy', T + 'base.mov'])

    # 2) capas: subtítulos, hook, badges
    fs = font(66, 800)
    fh = font(76, 800)
    fb = font(50, 700)
    subs = []
    for seg in timeline:
        if seg.get('nosub'):
            continue
        ch = chunk_words(seg['words'])
        for j, c in enumerate(ch):
            a = c[0]['a']
            b = ch[j + 1][0]['a'] if j + 1 < len(ch) else seg['b']
            subs.append((a, min(b, a + 2.6), [w['t'] for w in c]))

    def frame_overlay(t):
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        if t < spec['hook_dur']:
            y = SAFE_T + 120
            for line in spec['hook']:
                centered_line(im, y, line.split(), fh, keys)
                y += 96
        else:
            for seg in timeline:
                if seg['badge'] and seg['a'] <= t < seg['b']:
                    d = ImageDraw.Draw(im)
                    tw = d.textlength(seg['badge'], font=fb)
                    x0 = (W - tw) / 2 - 34
                    d.rounded_rectangle((x0, SAFE_T + 60, x0 + tw + 68, SAFE_T + 146), 43, fill=VERDE + (235,))
                    d.text((W / 2, SAFE_T + 103), seg['badge'], font=fb, fill=BLANCO, anchor='mm')
        fl = font(38, 600)
        for seg in timeline:
            if seg.get('label') and seg['a'] <= t < seg['b']:
                shadow_text(im, (SAFE_X, H - SAFE_B - 30), [(seg['label'], BLANCO)], fl)
        for a, b, words in subs:
            if spec.get('hide_subs_in_hook') and t < spec['hook_dur']:
                break
            if a <= t < b:
                y = H - SAFE_B - 170
                lines = [words]
                if len(' '.join(words)) > 16 and len(words) > 1:
                    k = min(range(1, len(words)), key=lambda i: max(len(' '.join(words[:i])), len(' '.join(words[i:]))))
                    lines = [words[:k], words[k:]]
                    y -= 84
                for ln in lines:
                    centered_line(im, y, [w.upper() for w in ln], fs, keys)
                    y += 84
        return im

    # 3) render cuadro por cuadro (cache de capas iguales)
    N = int(round(END * FPS))
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', T + 'base.mov', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '21', '-preset', 'medium',
                            '-pix_fmt', 'yuv420p', T + 'video.mp4'], stdin=subprocess.PIPE)
    cache = {}
    for n in range(N):
        raw = dec.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            break
        t = n / FPS
        key = (t < spec['hook_dur'],
               next((i for i, s in enumerate(timeline) if s['a'] <= t < s['b']), None),
               next((i for i, (a, b, _) in enumerate(subs) if a <= t < b), None))
        if key not in cache:
            cache = {key: frame_overlay(t)}
        fr = Image.frombytes('RGB', (W, H), raw).convert('RGBA')
        fr.alpha_composite(cache[key])
        enc.stdin.write(fr.convert('RGB').tobytes())
    dec.stdout.close()
    dec.wait()
    # cierre: logo animado sobre verde
    lg = logo_white(420)
    fc = font(50, 700)
    CL = spec.get('closer_dur', 2.6)
    for n in range(int(CL * FPS)):
        p = min(1, n / (0.7 * FPS))
        e = 1 - (1 - p) ** 3
        im = Image.new('RGBA', (W, H), VERDE + (255,))
        s = 0.9 + 0.1 * e
        l2 = lg.resize((int(lg.width * s), int(lg.height * s)), Image.LANCZOS)
        l2.putalpha(l2.split()[3].point(lambda v: int(v * e)))
        im.alpha_composite(l2, ((W - l2.width) // 2, int(620 + 30 * (1 - e))))
        if n > 0.6 * FPS:
            q = min(1, (n - 0.6 * FPS) / (0.4 * FPS))
            tl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            dd = ImageDraw.Draw(tl)
            y = 620 + lg.height + 110
            for line in spec['closer_text']:
                dd.text((W / 2, y), line, font=fc, fill=BLANCO + (int(255 * q),), anchor='mm')
                y += 66
            im.alpha_composite(tl)
        enc.stdin.write(im.convert('RGB').tobytes())
    enc.stdin.close()
    enc.wait()
    TOTAL = END + CL

    # 4) audio: limpieza de voz, silencio en el cierre, -14 LUFS en 2 pasadas
    af = (f"highpass=f=90,lowpass=f=12000,afftdn=nf=-28,"
          f"acompressor=threshold=-20dB:ratio=2.5:attack=10:release=200,apad=whole_dur={TOTAL},"
          f"afade=t=out:st={END - 0.25}:d=0.25")
    run(['ffmpeg', '-v', 'error', '-y', '-i', T + 'base.mov', '-vn', '-af', af, '-ar', '48000', T + 'voz.wav'])
    m = subprocess.run(['ffmpeg', '-nostats', '-i', T + 'voz.wav', '-af',
                        'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    d = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
    P = (f"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:"
         f"measured_thresh={d['input_thresh']}:offset={d['target_offset']}")
    out = os.path.join(HERE, f"parrot-L1-{spec['slug']}.mp4")
    run(['ffmpeg', '-v', 'error', '-y', '-i', T + 'video.mp4', '-i', T + 'voz.wav', '-map', '0:v', '-map', '1:a',
         '-c:v', 'copy', '-af', f'loudnorm=I=-14:TP=-1.5:LRA=11:{P}:linear=true', '-c:a', 'aac', '-b:a', '192k',
         '-ar', '48000', '-t', str(TOTAL), '-movflags', '+faststart', out])
    print('ok', spec['slug'], round(TOTAL, 1), 's')
    return out


if __name__ == '__main__':
    specs = json.load(open(sys.argv[1]))
    only = sys.argv[2:]
    for s in specs:
        if not only or s['slug'] in only:
            build(s, f"/tmp/claude-0/s/926565226940/scratchpad/build/{s['slug']}/")
