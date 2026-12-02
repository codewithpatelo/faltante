"""Dibuja docs/variantes.svg: las dos variantes comparadas en test, con lo que entra y sale de cada
paso, su prompt (skill), su modelo y sus herramientas, y el embudo común por el que pasan las dos.

    python scripts/variantes_svg.py
"""
import html
import textwrap
from pathlib import Path

from iconos import icono

W, H = 1200, 940
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif" font-size="12" fill="#1d1c1a">',
     '<defs><marker id="f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#333"/></marker></defs>',
     f'<rect width="{W}" height="{H}" fill="#fff"/>']
E = html.escape
COLOR = {"llm": ("#e6edfd", "#1d4ed8"), "cod": ("#eef0f3", "#4b5563"), "cla": ("#f1e8fd", "#6d28d9"),
         "api": ("#fdeedd", "#b45309"), "dat": ("#fff8e6", "#8a6a00")}


def texto(x, y, s, ancho, **k):
    lineas = textwrap.wrap(s, ancho)
    attrs = " ".join(f'{a.replace("_", "-")}="{v}"' for a, v in k.items())
    for i, l in enumerate(lineas):
        o.append(f'<text x="{x}" y="{y + i * 15}" {attrs}>{E(l)}</text>')
    return y + len(lineas) * 15


def paso(x, y, w, h, tipo, titulo, entra, sale, prompt, quien, iconos):
    bg, fg = COLOR[tipo]
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{bg}" stroke="{fg}" stroke-width="1.4"/>')
    o.append(f'<text x="{x + 12}" y="{y + 20}" font-weight="700" font-size="13">{E(titulo)}</text>')
    xi = x + w - 12
    for k in reversed(iconos):
        xi -= 20
        o.append(icono(k, xi, y + 7, 17))
    c = (w - 24) // 6.4
    yy = texto(x + 12, y + 38, "Entra: " + entra, int(c))
    if sale:
        yy = texto(x + 12, yy, "Sale: " + sale, int(c))
    if prompt:
        o.append(f'<text x="{x + 12}" y="{y + h - 10}" font-size="11" fill="{fg}"><tspan font-weight="700">{E(quien)}</tspan> · {E(prompt)}</text>')


def flecha(x1, y1, x2, y2):
    o.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="#333" stroke-width="1.5" marker-end="url(#f)"/>')


# columnas
L, R, CW = 30, 640, 530
o.append(f'<text x="{L}" y="30" font-size="17" font-weight="700">Workflow (el programa)</text>')
o.append(f'<text x="{R}" y="30" font-size="17" font-weight="700">Un único prompt (baseline)</text>')

entrada = "43.900 opiniones y preguntas de Mercado Libre y lo que se ofrece en cada búsqueda (test: 136 productos ancla de 71 búsquedas)"
paso(L, 45, CW, 62, "dat", "Entrada", entrada, None, "", "", ["ml"])
paso(R, 45, CW, 62, "dat", "Entrada", "los mismos textos y búsquedas, puestos en un solo prompt (535 mil tokens)", None, "", "", ["ml"])

pasos = [("llm", "1 · Personas", "cada opinión o pregunta", "qué quiere, qué le duele, qué gana y qué teme, con la cita del texto",
          "skills/leer_personas", "DeepSeek Flash", ["ds"]),
         ("cod", "2 · Grupos identificables", "las personas", "grupos por problema compartido que cruzan búsquedas",
          "embeddings y Ward, sin LLM", "código", ["cod"]),
         ("llm", "3 · Lienzo de propuesta de valor", "las personas típicas de cada grupo",
          "«‹grupo› que quiere… pero…», con trabajos, dolores y ganancias citados", "skills/armar_lienzo", "DeepSeek Flash", ["ds"]),
         ("llm", "4 · Productos sustitutos", "el lienzo y qué se elige y qué se deja pasar en sus búsquedas",
          "3 a 6 productos con búsqueda en Mercado Libre y en 1688", "skills/proponer_productos", "DeepSeek Flash", ["ds"]),
         ("llm", "5 · Restricciones", "cada producto", "libre, con trámite (ANMAT, ENACOM, SENASA) o prohibido",
          "skills/chequear_restricciones", "DeepSeek Flash", ["ds"])]
y = 125
for i, (t, ti, en, sa, pr, qu, ic) in enumerate(pasos):
    flecha(L + CW / 2, y - 16, L + CW / 2, y - 2)
    paso(L, y, CW, 82, t, ti, en, sa, pr, qu, ic)
    y += 100
y_izq = y - 18

paso(R, 125, CW, 140, "llm", "Una sola llamada", "objetivo, los datos, el proceso del programa descripto en 6 pasos y el formato de salida",
     "hipótesis finales en JSON: grupo, lienzo, producto, búsquedas en Mercado Libre y 1688, régimen, lote, precio y costo puesto estimados (las ofertas de 1688 y las reseñas las estima)",
     "data/evaluacion/test2/de_una.md", "DeepSeek Flash, razonando", ["ds"])
flecha(R + CW / 2, 109, R + CW / 2, 123)

# embudo común
YE = y_izq + 30
yo_alto = 32 + 150 + 22 + 56 + 24
o.append(f'<rect x="{L - 10}" y="{YE - 8}" width="{W - 2 * L + 20}" height="{yo_alto}" rx="12" fill="#fafaf7" stroke="#c9c5b8"/>')
o.append(f'<text x="{L + 300}" y="{YE + 16}" font-size="15" font-weight="700" fill="#444">Embudo común: mismos datos, jueces y umbrales para las dos variantes</text>')
flecha(L + CW / 2, y_izq, L + CW / 2, YE + 28)
flecha(R + CW / 2, 267, R + CW / 2, YE + 28)
o.append(f'<text x="{L + CW / 2 + 8}" y="{y_izq + 20}" font-size="11" fill="#555">productos propuestos</text>')
o.append(f'<text x="{R + CW / 2 + 8}" y="{YE + 10}" font-size="11" fill="#555">hipótesis propuestas</text>')
bw, by = 268, YE + 32
emb = [("cla", "Qué compite", "cada producto y su búsqueda en Mercado Libre", "publicaciones que compiten y marcas",
        "skills/juzgar_equivalencia", "Claude Haiku", ["ml", "cl"]),
       ("api", "¿Está en 1688?", "fotos de los líderes sin marca", "ofertas iguales, su variante y escalones de precio",
        "skills/mismo_producto", "Apify + Claude Sonnet", ["f", "ap", "cl"]),
       ("cod", "Seis chequeos", "ventas, reseñas, ofertas, pedido mínimo", "descarta o deja pasar, con motivo",
        "harness/converger.py", "código", ["ml", "cod"]),
       ("cod", "Valor y ranking", "lote, precio, costo puesto al dólar y yuan del día", "hipótesis por valor ajustado por riesgo",
        "harness/costo_puesto.py", "código", ["cod"])]
for i, (t, ti, en, sa, pr, qu, ic) in enumerate(emb):
    x = L + i * (bw + 22)
    paso(x, by, bw, 150, t, ti, en, sa, pr, qu, ic)
    if i:
        flecha(x - 20, by + 75, x - 2, by + 75)
yo = by + 172
o.append(f'<rect x="{L}" y="{yo}" width="{W - 2 * L}" height="56" rx="8" fill="#fff" stroke="#222" stroke-width="1.5"/>')
o.append(f'<text x="{W / 2}" y="{yo + 22}" text-anchor="middle" font-weight="700" font-size="13">Salida de las dos: «Conviene importar N unidades de X de 1688 a $A puestas en Argentina y venderlo a $B a ‹grupo›…»</text>')
o.append(f'<text x="{W / 2}" y="{yo + 42}" text-anchor="middle" font-size="12">con su evidencia, su valor ajustado por riesgo y el costo de haberla descubierto</text>')
flecha(W / 2, by + 152, W / 2, yo - 2)
o.append("</svg>")
Path(__file__).resolve().parent.parent.joinpath("docs/variantes.svg").write_text("\n".join(o), encoding="utf-8")
