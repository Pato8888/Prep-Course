#!/usr/bin/env python3
"""Arma CATALOGO.md a partir de codigos.json (listado del Drive), analisis/*.json
(duración y transcripción) y las descripciones de abajo (mirando las hojas de contacto)."""
import json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(f"{AQUI}/codigos.json"))
an = {}
for f in os.listdir(f"{AQUI}/analisis"):
    an[f[:-5]] = json.load(open(f"{AQUI}/analisis/{f}"))

# Frases que whisper inventa sobre silencio o música: no son habla real.
FALSAS = ("Suscríbete", "Amara.org", "¡Adiós!", "¡Ay, tío!")

# Descripción visual (cuadro por cuadro en hojas/). Reutilizable = sin subtítulos pegados.
DESC = {
    "A01": ("Animación terminada: dos edificios violetas, 'En la misma cuadra hay dos empresas… Mismo producto. Mismo precio… Pero una cierra ventas. Y la otra, no.' Textos pegados.", "Solo como pieza terminada", "Parte 1 de la animación"),
    "A02": ("Animación: 'Un cliente pide presupuesto a las dos'. Celular con chat: una responde en minutos y propone próximo paso, la otra 2 días después; embudo 'Y nadie hace seguimiento'. Textos pegados.", "Solo como pieza terminada", "Parte 2"),
    "A03": ("Animación: '¿A quién le compra? La diferencia no es el producto. Es el proceso.' Edificio con etapas Lead → Respuesta → Reunión → Propuesta → Cierre. Textos pegados.", "Solo como pieza terminada", "Parte 3"),
    "A04": ("Placa de cierre: 'Comentá PROCESO y te mostramos dónde se te escapan las ventas', caja de comentario animada y logo WAU lima.", "Sí: placa de CTA reutilizable (cambiando la palabra)", "Mejor: 4,5-6,0 s (logo)"),
    "J12": ("Exterior de nave/oficina moderna negra, paneo con cielo nublado.", "Sí, B-roll", "Cliente sin identificar"),
    "J13": ("Interior de oficina tipo cowork/comedor (mesas de madera, techo negro, plantas), paneo.", "Sí, B-roll", ""),
    "J701": ("Sala de reuniones con ventanal a la ciudad: personas trabajando en una mesa con notebooks. Charla de fondo.", "Sí, B-roll (con caras de terceros)", "Mejor: 0-4 s"),
    "J702": ("Misma sala: travelling desde sillones hasta la mesa de reunión con 5 personas.", "Sí, B-roll (con caras de terceros)", "Mejor: 3,5-8 s"),
    "J703": ("Oficina abierta grande con puestos de trabajo, travelling.", "Sí, B-roll", ""),
    "J704": ("Recepción con logo 'BECERRA BURSÁTIL' en la pared; un socio entra caminando.", "Solo con permiso del cliente (se lee la marca)", "Logo visible 4,3-5,6 s"),
    "J705": ("Hall de edificio corporativo con molinetes; un socio (camisa celeste, mochila) entra.", "Sí, B-roll 'llegando al cliente'", "Mejor: 1,5-4,4 s"),
    "J706": ("Fachada de edificio histórico con torre moderna detrás, vereda con autos.", "Sí, B-roll de ciudad", ""),
    "J707": ("Nave industrial metalúrgica: máquinas, tubos de gas, puente grúa.", "Sí, B-roll industria", ""),
    "J708": ("Nave industrial: racks con marca 'GESTAMP' y autoelevador.", "Ojo: se lee una marca de terceros 0-2 s", "Usar 2,7-4,6 s"),
    "J709": ("Taller metalúrgico: operario en plegadora, pila de perfiles de acero.", "Sí, B-roll industria", "Mejor: 4,9-8,3 s"),
    "J710": ("Tele con presentación de WAU: portada 'GROWTH', 'Alineación de expectativas', 'Nuestros objetivos con SANATORIO…', 'Fases del proyecto'.", "Ojo: se lee el nombre del cliente 3,0-4,0 s", "Portada WAU 0-1,5 s"),
    "M01": ("Video familiar: nena chica en un baño con una mujer.", "NO: personas privadas y una menor", ""),
    "M02": ("Video familiar: mujer y nena comiendo papas fritas en un local infantil.", "NO: personas privadas y una menor", ""),
    "M09": ("Video familiar: mujer y nena con un peluche en un shopping.", "NO: personas privadas y una menor", ""),
    "M10": ("Video familiar: mujer y nena recostadas en un deck al aire libre.", "NO: personas privadas y una menor", ""),
    "M16": ("Video familiar: nena en un trencito de juegos, mujer al lado.", "NO: personas privadas y una menor", ""),
    "M19": ("Video familiar: mujer caminando junto a una nena en un autito, calle de barrio.", "NO: personas privadas y una menor", "Duplicado de M20"),
    "M20": ("Igual a M19.", "NO", "Duplicado"),
    "M31": ("Video familiar en auto: mujer y nena dormida en sillita.", "NO: personas privadas y una menor", ""),
    "O22": ("Socio (camisa celeste) sentado en sillón naranja, oficina con plantas, micrófono corbatero. 1 s.", "Muy corto: solo como corte", ""),
    "O23": ("Mismo plano que O22, empieza a hablar ('Sentís que tu…'). 0,8 s.", "Muy corto: solo como corte", ""),
    "S08": ("Los dos socios en la mesa de madera de la oficina con notebooks, plano picado; uno se para.", "Sí, B-roll 'trabajando'", "Mejor: 0-3,5 s"),
    "S10": ("Socio (camisa blanca) en notebook y anotador, oficina luminosa con cortinas blancas.", "Sí, B-roll", "Mejor: 0,7-5,1 s"),
    "S11": ("Los dos socios mirando la notebook juntos; uno explica ('te voy a presentar el…').", "Sí, B-roll (audio no sirve)", "Mejor: 2,3-6,8 s"),
    "V03": ("Jornada Vistage en Colonia Caroya: sala con mesas redondas, gente conversando, pantalla al fondo.", "Sí, B-roll de evento (caras de terceros)", ""),
    "V06": ("Un socio (saco beige) conversando junto a pantalla con 'WAU · VISTAGE'.", "Sí, B-roll de evento", "Pantalla con logos 3,7-6,7 s"),
    "V18": ("Sala llena en mesas redondas durante la jornada, pantalla con presentación.", "Sí, B-roll 'capacitación'", "Mejor: 3,4-5,9 s"),
    "V33": ("Ruta con alamedas, desde el auto (llegando a la jornada).", "Sí, B-roll de transición", ""),
}
FOTOS = {
    "D10": "Socio (camisa blanca) en la mesa de madera con notebook y anotador, plano general.",
    "D11": "Mismo, plano medio escribiendo en el anotador.",
    "D12": "Mismo, plano medio escribiendo.",
    "D13": "Mismo, plano medio mirando el anotador.",
    "D14": "Mismo, plano medio.",
    "D15": "Mismo, plano general con lámpara.",
    "S01": "Los dos socios en el sillón de la oficina, uno sentado y otro apoyado, riéndose.",
    "S02": "Misma escena que S01, otra toma.",
    "S07": "Los dos socios (suéter negro) sentados detrás de una mesa, sonriendo a cámara: foto de retrato.",
    "S18": "Captura de celular de una nota de voz con foto de los dos socios en el sillón.",
}

CARPETAS = [
    ("D", "Crudo Diciembre (grabación del 11/12, subida el 14/12)"),
    ("O", "Crudo Octubre"),
    ("S", "Crudo Septiembre"),
    ("J", "Crudo | Julio 2026"),
    ("J7", "Crudo | Julio 2026 / 17072026 (visitas a clientes)"),
    ("V", "Crudo | Julio 2026 / Crudo - Vistage | Colonia Caroya"),
    ("M", "wau DIA DE LA MADRE"),
    ("A", "Video wau motion graphics (terminado)"),
    ("C", "WAU · Carrusel clientes (publicado el 18/11)"),
]


def pref(cod):
    return "J7" if cod.startswith("J7") else cod.rstrip("0123456789")


def mmss(s):
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


out = []
w = out.append
w("# Catálogo del Drive — WAU\n")
w("Generado con `armar_catalogo.py`. Hojas de contacto en `hojas/` (6 cuadros por video con su segundo).\n")
leidos = sum(1 for r in rows if r["cod"] in an or r["cod"] in FOTOS or r["cod"].startswith("C"))
w(f"**{len(rows)} archivos** en total ({sum(1 for r in rows if r['mimeType'].startswith('video'))} videos). "
  f"Pude abrir **{leidos}**, los que pesan menos de 10 MB. Los demás son privados y pasan el límite del conector: "
  "figuran como NO LEÍDO hasta que las carpetas se compartan como \"cualquier persona con el enlace\".\n")
for p, nombre in CARPETAS:
    rs = [r for r in rows if pref(r["cod"]) == p]
    if not rs:
        continue
    mb = sum(int(r["fileSize"] or 0) for r in rs) / 1e6
    w(f"\n## {nombre}\n")
    w(f"{len(rs)} archivos · {mb:,.0f} MB\n")
    if p == "C":
        w("16 placas PNG del carrusel de clientes. Ver `hojas/carrusel.jpg`. Datos que confirma: 40 empresas, "
          "+390 profesionales entrenados (+60 dueños/socios/directores, +60 gerentes/jefes, +270 vendedores), "
          "63 directores y dueños acompañados, \"Desde Córdoba, Argentina\". Se ven los logos de los 40 clientes.\n")
        continue
    w("| Código | Archivo | MB | Duración | Fecha | Qué se ve | ¿Se puede reutilizar? | Mejor tramo / nota | Habla (transcripción) |")
    w("|---|---|---|---|---|---|---|---|---|")
    for r in rs:
        c = r["cod"]
        mbf = f"{int(r['fileSize'] or 0) / 1e6:,.0f}"
        if c in an:
            a = an[c]
            habla = " / ".join(f"{s['ini']}s: {s['texto']}" for s in a["transcripcion"]
                               if not any(x in s["texto"] for x in FALSAS)) or "sin voz"
            d, reu, nota = DESC.get(c, ("", "", ""))
            w(f"| {c} | {r['title']} | {mbf} | {mmss(a['duracion'])} ({a['duracion']} s) | {a['fecha'][:10]} | {d} | {reu} | {nota} | {habla[:160]} |")
        elif c in FOTOS:
            w(f"| {c} | {r['title']} | {mbf} | foto | {r['createdTime'][:10]} | {FOTOS[c]} | Sí, foto real del equipo | `hojas/fotos.jpg` | — |")
        else:
            w(f"| {c} | {r['title']} | {mbf} | ? | subido {r['createdTime'][:10]} | NO LEÍDO (privado, más de 10 MB) | ? | | |")
extra = open(f"{AQUI}/resumen.md").read() if os.path.exists(f"{AQUI}/resumen.md") else ""
open(f"{AQUI}/CATALOGO.md", "w").write("\n".join(out) + "\n" + extra)
print("ok", len(rows))
