# Hoja de vistas: 6 cuadros por Reel (incluye el primer cuadro y la placa final) con la zona segura marcada.
import subprocess, json, os, sys
from PIL import Image, ImageDraw, ImageFont
BASE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(BASE, 'videos')
specs = json.load(open(os.path.join(BASE, 'specs.json')))
TW, TH = 216, 384; F = ImageFont.truetype('/usr/local/share/fonts/montserrat/Montserrat-Bold.ttf', 22)
rows = []
for s in specs:
    f = f"{V}/plenty-{s['slug']}.mp4"
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)
    ts = [0.05, 1.5] + [dur * k for k in (0.35, 0.55, 0.78)] + [dur - 0.5]
    ims = []
    for t in ts:
        o = f'/tmp/claude-0/hoja_{t:.2f}.png'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', f, '-frames:v', '1', '-vf', f'scale={TW}:{TH}', o], check=True)
        im = Image.open(o).convert('RGB'); d = ImageDraw.Draw(im)
        d.rectangle([0, 230 * TH / 1920, TW - 1, 1440 * TH / 1920], outline=(255, 80, 80))  # zona segura
        d.line([TW - 230 * TW / 1080, 1000 * TH / 1920, TW - 230 * TW / 1080, 1440 * TH / 1920], fill=(255, 80, 80))
        ims.append(im)
    rows.append((s['slug'], round(dur, 1), ims))
G = 10; L = 60
sheet = Image.new('RGB', (G + 6 * (TW + G), len(rows) * (TH + L + G) + G), 'white'); d = ImageDraw.Draw(sheet)
for r, (slug, dur, ims) in enumerate(rows):
    y = G + r * (TH + L + G)
    d.text((G, y + 14), f'{slug}  ·  {dur} s', font=F, fill=(9, 45, 71))
    for i, im in enumerate(ims): sheet.paste(im, (G + i * (TW + G), y + L))
out = os.path.join(BASE, 'hoja-de-vistas.jpg'); sheet.save(out, quality=85); print(out, sheet.size)
