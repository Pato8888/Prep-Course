"""Muestra a qué segundo de la fuente corresponde cada segundo del reel: python3 mapa.py specs.json slug t1 t2 ..."""
import json, sys
sys.path.insert(0, ".")
import build
sp = {s["slug"]: s for s in json.load(open(sys.argv[1]))}[sys.argv[2]]
segs = build.apretar(sp["segs"], sp.get("src")) if sp.get("apretar") else sp["segs"]
for t in map(float, sys.argv[3:]):
    acc = 0
    for seg in segs:
        cod, a, b = seg if len(seg) == 3 else (sp["src"], *seg)
        if acc + (b - a) > t:
            print(f"reel {t:6.2f} -> {cod} {a + t - acc:7.2f}   (tramo {a}-{b})"); break
        acc += b - a
