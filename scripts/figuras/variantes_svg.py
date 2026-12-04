"""Dibuja docs/variantes.svg: la arquitectura de los dos patrones comparados en test, con la misma
plantilla de agente: entorno que entra, núcleo (planificación y modelo), instrucciones, herramientas,
memoria y salida. Lo que un patrón no tiene queda punteado.

    python scripts/figuras/variantes_svg.py
"""
import html
from pathlib import Path

from iconos import icono

W, H = 1430, 720
E = html.escape
C = {"prompt": ("#f1e8fd", "#6d28d9"), "llm": ("#e6edfd", "#1d4ed8"), "cod": ("#eef0f3", "#4b5563"),
     "tool": ("#fdeedd", "#b45309"), "ext": ("#fff8e6", "#8a6a00"), "es": ("#ffffff", "#222"), "no": ("#ffffff", "#9ca3af")}
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif" font-size="12" fill="#1d1c1a">',
     '<defs><marker id="f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#444"/></marker></defs>',
     f'<rect width="{W}" height="{H}" fill="#fff"/>']


def texto(x, y, t, tam=11, peso=400, color="#1d1c1a", ancla="start", mono=False):
    fam = ' font-family="Menlo, monospace"' if mono else ""
    o.append(f'<text x="{x}" y="{y}" font-size="{tam}" font-weight="{peso}" fill="{color}" text-anchor="{ancla}"{fam}>{E(t)}</text>')


def caja(x, y, w, h, k, titulo, lineas=(), logos=(), mono=(), rx=10):
    bg, fg = C[k]
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{bg}" stroke="{fg}" stroke-width="1.5"'
             + (' stroke-dasharray="5 4"' if k == "no" else "") + "/>")
    texto(x + 10, y + 20, titulo, 12, 700, "#9ca3af" if k == "no" else "#1d1c1a")
    xi = x + w - 6
    for lg in reversed(logos):
        xi -= 19
        o.append(icono(lg, xi, y + 6, 15))
    for i, l in enumerate(lineas):
        m = i in mono
        texto(x + 10, y + 38 + i * 15, l, 9.5 if m else 10.5, color="#9ca3af" if k == "no" else fg, mono=m)


def linea(x1, y1, x2, y2, flecha=True):
    o.append(f'<path d="M{x1} {y1} L{x2} {y2}" fill="none" stroke="#444" stroke-width="1.4"' + (' marker-end="url(#f)"' if flecha else "") + "/>")


def panel(x0, titulo, sub, entrada, plan, modelo, instr, herr, memoria, externos, jueces=()):
    # entorno que entra
    caja(x0 + 80, 14, 400, 66, "ext", "Entorno: Mercado Libre (capturado antes)", entrada)
    o.append(icono("ml", x0 + 455, 20, 18))
    linea(x0 + 280, 80, x0 + 280, 118)
    # el agente
    o.append(f'<rect x="{x0}" y="120" width="560" height="430" rx="16" fill="#fcfcfa" stroke="#222" stroke-width="2" stroke-dasharray="9 5"/>')
    texto(x0 + 16, 146, titulo, 16, 700)
    texto(x0 + 16, 164, sub, 11, color="#555")
    # núcleo: planificación y modelo
    o.append(f'<rect x="{x0 + 176}" y="186" width="208" height="214" rx="12" fill="#fff" stroke="#222" stroke-width="1.5"/>')
    texto(x0 + 280, 204, "Núcleo", 12, 700, ancla="middle")
    caja(x0 + 186, 214, 188, 84, *plan)
    caja(x0 + 186, 308, 188, 84, *modelo)
    # alrededor
    caja(x0 + 12, 186, 150, 214, *instr)
    caja(x0 + 398, 186, 150, 144 if jueces else 214, *herr)
    caja(x0 + 12, 440, 240, 70, *memoria)
    linea(x0 + 162, 293, x0 + 184, 293)                  # instrucciones -> núcleo
    linea(x0 + 384, 293, x0 + 396, 293)                  # núcleo -> herramientas
    linea(x0 + 215, 400, x0 + 215, 438)                  # núcleo -> memoria
    # salida
    linea(x0 + 330, 400, x0 + 330, 578)
    caja(x0 + 180, 580, 260, 66, "es", "Salida: hipótesis rankeadas", ["«Conviene importar N unidades de X", "de 1688 a $A y venderlo a $B a…»"])
    o.append(f'<rect x="{x0 + 456}" y="594" width="104" height="38" rx="19" fill="#fff" stroke="#222" stroke-width="1.5"/>')
    texto(x0 + 508, 617, "Usuario", 12, 700, ancla="middle")
    linea(x0 + 440, 613, x0 + 454, 613)
    # otros agentes: los jueces, cada uno con su modelo y su skill; no saben quién propuso
    for i, (t, lineas, lg) in enumerate(jueces):
        y, ym = (322, 360) if i == 0 else (420, 459)
        o.append(f'<rect x="{x0 + 600}" y="{y}" width="180" height="78" rx="10" fill="#fcfcfa" stroke="#222" stroke-width="1.5" stroke-dasharray="6 4"/>')
        texto(x0 + 610, y + 18, t, 11.5, 700)
        o.append(icono(lg, x0 + 758, y + 6, 15))
        for j, l in enumerate(lineas):
            texto(x0 + 610, y + 36 + j * 15, l, 10, color=C["llm"][1] if j == 0 else C["prompt"][1], mono=j == 1)
        pts = [(x0 + 384, 360), (x0 + 598, 360)] if i == 0 else [(x0 + 384, 388), (x0 + 568, 388), (x0 + 568, ym), (x0 + 598, ym)]
        o.append('<path d="M' + " L".join(f"{a} {b}" for a, b in pts) + '" fill="none" stroke="#444" stroke-width="1.4" marker-end="url(#f)"/>')
    # servicios externos que usan las herramientas
    for i, (t, s, lg) in enumerate(externos):
        y = 186 + i * 64
        caja(x0 + 572, y, 136, 58, "ext", t, [s], lg, rx=29)
        linea(x0 + 548, y + 29, x0 + 570, y + 29)

panel(20, "Patrón Workflow", "harness/: el código decide qué paso sigue y qué hace el modelo en cada uno",
      ["opiniones, preguntas y búsquedas de 136 productos;", "reseñas de los líderes"],
      ("cod", "Planificación: código", ["10 pasos en orden fijo:", "divergentes y convergentes;", "valida cada salida y reintenta"]),
      ("llm", "Modelo (por API)", ["DeepSeek Flash:", "lee personas, arma el lienzo,", "propone y dice el régimen"], ("ds",)),
      ("prompt", "Instrucciones", ["4 skills (SKILL.md):", "leer_personas", "armar_lienzo", "proponer_productos", "chequear_restricciones"], (), (1, 2, 3, 4)),
      ("tool", "Herramientas", ["proveedores.py:", "búsqueda por imagen", "en 1688", "tipo de cambio del día", "las llama el código"]),
      ("cod", "Memoria (data/)", ["salida de cada paso y traza de", "cada llamada: tokens, USD, segundos"]),
      [("1688", "vía Apify", ("f", "ap")), ("Tipo de cambio", "dolarapi, er-api", ())],
      [("Juez: qué compite", ["Claude Haiku", "juzgar_equivalencia"], "cl"),
       ("Juez: ¿mismo producto?", ["Claude Sonnet, con fotos", "mismo_producto"], "cl")])

panel(850, "Patrón One-Shot", "de_una.py: una sola llamada, de la entrada a la salida",
      ["las mismas opiniones, preguntas y búsquedas;", "sin reseñas"],
      ("no", "Sin planificación", ["el modelo sigue los 10 pasos", "descriptos en el prompt"]),
      ("llm", "Modelo (por API)", ["DeepSeek Flash,", "una llamada razonando"], ("ds",)),
      ("prompt", "Instrucciones", ["1 prompt (de_una.md):", "el objetivo, la entrada,", "los 10 pasos descriptos", "y el formato de salida"]),
      ("no", "Sin herramientas", ["1688 y las reseñas:", "las estima el modelo"]),
      ("no", "Sin memoria", ["todo ocurre en una llamada"]),
      [])

# leyenda
ly = H - 26
x = 20
for k, t in (("prompt", "instrucciones"), ("llm", "modelo"), ("cod", "código"), ("tool", "herramienta"), ("ext", "afuera del agente"), ("no", "no lo tiene")):
    bg, fg = C[k]
    o.append(f'<rect x="{x}" y="{ly}" width="28" height="16" rx="4" fill="{bg}" stroke="{fg}"' + (' stroke-dasharray="4 3"' if k == "no" else "") + "/>")
    texto(x + 36, ly + 12, t, 11.5)
    x += 36 + len(t) * 6.4 + 28
o.append(f'<rect x="{x}" y="{ly}" width="28" height="16" rx="4" fill="none" stroke="#222" stroke-width="2" stroke-dasharray="6 4"/>')
texto(x + 36, ly + 12, "borde de un agente (los jueces son agentes aparte)", 11.5)
# título arriba: se corre todo el dibujo hacia abajo
TITULO, ALTO = "¿El problema justifica ingeniería?", 50
o[0] = o[0].replace(f'viewBox="0 0 {W} {H}"', f'viewBox="0 0 {W} {H + ALTO}"')
o[2] = f'<rect width="{W}" height="{H + ALTO}" fill="#fff"/>'
o.insert(3, f'<text x="{W / 2}" y="34" text-anchor="middle" font-size="24" font-weight="700">{E(TITULO)}</text><g transform="translate(0,{ALTO})">')
o.append("</g></svg>")
Path(__file__).resolve().parents[2].joinpath("docs/variantes.svg").write_text("\n".join(o), encoding="utf-8")
