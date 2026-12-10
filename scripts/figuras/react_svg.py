"""Dibuja docs/react.svg (tema oscuro, para las diapositivas): el próximo paso, un agente ReAct, con
la misma plantilla de agente que docs/variantes.svg. Marca qué queda igual que en el Patrón Workflow:
así se ve qué se ablaciona (el código que fija el camino) y qué no.

    python scripts/figuras/react_svg.py
"""
import html
from pathlib import Path

from iconos import icono

W, H = 1180, 580
E = html.escape
FONDO, TEXTO, TENUE, FLECHA, IGUAL = "#0C1120", "#ECEFF7", "#8C97B6", "#C4CBE0", "#34D399"
C = {"prompt": ("#241A42", "#A78BFA", "#D8C8FF"), "llm": ("#14214A", "#5B8CFF", "#B8CCFF"),
     "tool": ("#35210F", "#FF7A2D", "#FFC29E"), "ext": ("#2C2710", "#D4A72C", "#F2D98A"),
     "es": ("#151B2E", "#8C97B6", "#ECEFF7")}
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif" fill="{TEXTO}">',
     f'<defs><marker id="f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="{FLECHA}"/></marker>'
     '<marker id="b" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#5B8CFF"/></marker></defs>',
     f'<rect width="{W}" height="{H}" rx="24" fill="{FONDO}"/>']


def texto(x, y, t, tam=15, peso=400, color=TEXTO, ancla="start"):
    o.append(f'<text x="{x}" y="{y}" font-size="{tam}" font-weight="{peso}" fill="{color}" text-anchor="{ancla}">{E(t)}</text>')


def caja(x, y, w, h, k, titulo, lineas=(), logos=(), igual=False, rx=12):
    bg, borde, letra = C[k]
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{bg}" stroke="{borde}" stroke-width="2"/>')
    texto(x + 16, y + 28, titulo, 17, 700)
    xi = x + w - 10
    for lg in reversed(logos):
        xi -= 24
        o.append(icono(lg, xi, y + 10, 20))
    for i, l in enumerate(lineas):
        texto(x + 16, y + 54 + i * 21, l, 15, color=letra)
    if igual:
        texto(x + w - 12, y + h - 12, "= Workflow", 13, 700, IGUAL, "end")


def flecha(pts, color=FLECHA, marca="f", etiqueta=None, en=None, curva=False, tam=13):
    d = f"M{pts[0][0]} {pts[0][1]} Q{pts[1][0]} {pts[1][1]} {pts[2][0]} {pts[2][1]}" if curva else \
        "M" + " L".join(f"{a} {b}" for a, b in pts)
    o.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2" marker-end="url(#{marca})"/>')
    if etiqueta:
        texto(en[0], en[1], etiqueta, tam, 700, color)


# entrada: la misma que el Workflow
caja(205, 12, 500, 74, "ext", "Entrada: Mercado Libre (capturado antes)", ["opiniones, preguntas, búsquedas y reseñas"], ("ml",), igual=True)
flecha([(455, 86), (455, 116)])

# el agente
o.append(f'<rect x="12" y="118" width="886" height="410" rx="20" fill="#0F1528" stroke="{TENUE}" stroke-width="2" stroke-dasharray="10 6"/>')
texto(32, 150, "Agente ReAct", 22, 700)
texto(32, 174, "el camino no lo fija el código: el modelo elige la próxima tool en cada vuelta", 15, color=TENUE)

# instrucciones y modelo (columna izquierda)
caja(32, 196, 230, 228, "prompt", "Instrucciones", ["el objetivo", "el mismo formato de salida"])
# los skills, módulo propio dentro de las instrucciones
o.append('<rect x="44" y="284" width="206" height="128" rx="10" fill="#1A1233" stroke="#A78BFA" stroke-width="1.5"/>')
texto(56, 305, "Skills (los mismos 4)", 15, 700)
for i, sk in enumerate(["leer_personas", "armar_lienzo", "proponer_productos", "chequear_restricciones"]):
    o.append(f'<text x="56" y="{326 + i * 18}" font-size="13" fill="#D8C8FF" font-family="Menlo, monospace">{sk}</text>')
texto(240, 402, "= Workflow", 13, 700, IGUAL, "end")
caja(32, 436, 230, 76, "llm", "Modelo (por API)", ["DeepSeek Flash"], ("ds",), igual=True)
flecha([(262, 310), (288, 310)])
flecha([(262, 474), (288, 474)])

# el bucle cognitivo, con los pasos ReAct adentro
bx, by, bw, bh = 290, 196, 360, 310
caja(bx, by, bw, bh, "llm", "Bucle cognitivo (ReAct)")
cx = bx + bw / 2


def paso(x, y, t):
    o.append(f'<rect x="{x - 58}" y="{y - 19}" width="116" height="38" rx="19" fill="#0C1120" stroke="#5B8CFF" stroke-width="2"/>')
    texto(x, y + 6, t, 16, 700, "#B8CCFF", "middle")


R, A, O = (cx, by + 82), (cx + 85, by + 222), (cx - 85, by + 222)
paso(*R, "Razonar")
paso(*A, "Actuar")
paso(*O, "Observar")
flecha([(R[0] + 30, R[1] + 19), (A[0] + 10, R[1] + 40), (A[0] + 10, A[1] - 21)], "#5B8CFF", "b", curva=True)
flecha([(A[0] - 58, A[1]), (cx, A[1] + 40), (O[0] + 58, O[1])], "#5B8CFF", "b", curva=True)
flecha([(O[0] - 10, O[1] - 20), (O[0] - 10, R[1] + 6), (R[0] - 60, R[1])], "#5B8CFF", "b", curva=True)
texto(cx, by + 292, "la trayectoria queda en el contexto", 13, color="#B8CCFF", ancla="middle")

# verificador del objetivo: ida y vuelta con Razonar
caja(682, 196, 200, 120, "es", "Verificador", ["¿se puede medir?", "guardrail en código,", "como el Workflow"])
flecha([(R[0] + 58, R[1] - 9), (680, R[1] - 9)], etiqueta="propone", en=(R[0] + 66, R[1] - 17))
flecha([(680, R[1] + 11), (R[0] + 60, R[1] + 11)], etiqueta="no: otra vuelta", en=(R[0] + 66, R[1] + 31))

# herramientas: las mismas tools, ida y vuelta con Actuar
caja(682, 350, 200, 120, "tool", "Herramientas", ["las mismas tools:", "1688 por imagen,", "tipo de cambio"], igual=True)
flecha([(A[0] + 58, A[1] - 9), (680, A[1] - 9)], etiqueta="llamada", en=(A[0] + 62, A[1] - 16), tam=12)
flecha([(680, A[1] + 11), (A[0] + 60, A[1] + 11)], etiqueta="resultado", en=(A[0] + 62, A[1] + 30), tam=12)
for i, (t, s2, lg) in enumerate([("1688", "vía Apify", ("f", "ap")), ("Tipo de cambio", "del día", ())]):
    y = 352 + i * 84
    caja(930, y, 220, 72, "ext", t, [s2], lg, rx=36)
    flecha([(882, 410), (906, 410), (906, y + 36), (928, y + 36)])

# salida: la misma
flecha([(882, 256), (928, 256)], etiqueta="sí", en=(896, 248))
caja(930, 210, 220, 96, "es", "Salida", ["hipótesis rankeadas,", "el mismo formato"], igual=True)
o.append(f'<rect x="970" y="128" width="140" height="40" rx="20" fill="{FONDO}" stroke="{TEXTO}" stroke-width="2"/>')
texto(1040, 154, "Usuario", 16, 700, ancla="middle")
flecha([(1040, 210), (1040, 170)])

# leyenda
texto(W - 16, H - 14, "= Workflow: igual que en el Patrón Workflow", 13, 700, IGUAL, "end")
o.append("</svg>")
Path(__file__).resolve().parents[2].joinpath("docs/react.svg").write_text("\n".join(o), encoding="utf-8")
