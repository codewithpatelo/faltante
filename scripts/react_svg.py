"""Dibuja docs/react.svg: el próximo paso, un agente ReAct, con la misma plantilla de agente que
docs/variantes.svg. Marca qué queda igual que en el Patrón Workflow: así se ve qué se ablaciona
(el código que fija el camino) y qué no (entrada, objetivo, skills, tools, modelo y salida).

    python scripts/react_svg.py
"""
import html
from pathlib import Path

from iconos import icono

W, H = 980, 650
E = html.escape
C = {"prompt": ("#f1e8fd", "#6d28d9"), "llm": ("#e6edfd", "#1d4ed8"), "cod": ("#eef0f3", "#4b5563"),
     "tool": ("#fdeedd", "#b45309"), "ext": ("#fff8e6", "#8a6a00"), "es": ("#ffffff", "#222")}
IGUAL = "#047857"
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif" font-size="12" fill="#1d1c1a">',
     '<defs><marker id="f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#444"/></marker></defs>',
     f'<rect width="{W}" height="{H}" fill="#fff"/>']


def texto(x, y, t, tam=11, peso=400, color="#1d1c1a", ancla="start", mono=False):
    fam = ' font-family="Menlo, monospace"' if mono else ""
    o.append(f'<text x="{x}" y="{y}" font-size="{tam}" font-weight="{peso}" fill="{color}" text-anchor="{ancla}"{fam}>{E(t)}</text>')


def caja(x, y, w, h, k, titulo, lineas=(), logos=(), mono=(), rx=10, igual=False):
    bg, fg = C[k]
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{bg}" stroke="{fg}" stroke-width="1.5"/>')
    texto(x + 10, y + 20, titulo, 12, 700)
    xi = x + w - 6
    for lg in reversed(logos):
        xi -= 19
        o.append(icono(lg, xi, y + 6, 15))
    for i, l in enumerate(lineas):
        m = i in mono
        texto(x + 10, y + 38 + i * 15, l, 9.5 if m else 10.5, color=fg, mono=m)
    if igual:
        texto(x + w - 8, y + h - 8, "= Workflow", 9.5, 700, IGUAL, "end")


def linea(pts, etiqueta=None, en=None):
    o.append('<path d="M' + " L".join(f"{a} {b}" for a, b in pts) + '" fill="none" stroke="#444" stroke-width="1.4" marker-end="url(#f)"/>')
    if etiqueta:
        texto(en[0], en[1], etiqueta, 10.5, 700, "#444")


# entorno que entra: el mismo que el Workflow
caja(240, 14, 400, 66, "ext", "Entorno: Mercado Libre (capturado antes)",
     ["opiniones, preguntas y búsquedas de 136 productos;", "reseñas de los líderes"], igual=True)
o.append(icono("ml", 615, 20, 18))
linea([(440, 80), (440, 118)])

# el agente
o.append('<rect x="20" y="120" width="760" height="400" rx="16" fill="#fcfcfa" stroke="#222" stroke-width="2" stroke-dasharray="9 5"/>')
texto(36, 146, "Agente ReAct (próximo paso, no implementado)", 16, 700)
texto(36, 164, "el modelo decide qué tool usar en cada vuelta, hasta que el verificador da el objetivo por cumplido", 11, color="#555")

# instrucciones: objetivo, los mismos skills y el mismo formato de salida
caja(32, 186, 170, 230, "prompt", "Instrucciones",
     ["el objetivo", "los mismos 4 skills:", "leer_personas", "armar_lienzo", "proponer_productos", "chequear_restricciones",
      "el mismo formato de salida"], mono=(2, 3, 4, 5), igual=True)

# núcleo: bucle cognitivo y modelo
o.append('<rect x="216" y="186" width="300" height="230" rx="12" fill="#fff" stroke="#222" stroke-width="1.5"/>')
texto(366, 204, "Núcleo", 12, 700, ancla="middle")
caja(226, 214, 280, 104, "llm", "Planificación: bucle cognitivo",
     ["lo decide el modelo, no el código:", "razonar → elegir una tool → observar", "y volver a razonar"])
# flecha circular del bucle
o.append('<path d="M470 262 a20 20 0 1 1 -2 -20" fill="none" stroke="#1d4ed8" stroke-width="1.6" marker-end="url(#f)"/>')
caja(226, 328, 280, 78, "llm", "Modelo (por API)", ["DeepSeek Flash"], ("ds",), igual=True)
linea([(202, 300), (214, 300)])

# herramientas: las mismas tools
caja(530, 186, 160, 128, "tool", "Herramientas",
     ["las mismas tools:", "búsqueda por imagen", "en 1688", "tipo de cambio del día"], igual=True)
linea([(516, 250), (528, 250)])
for i, (t, s, lg) in enumerate([("1688", "vía Apify", ("f", "ap")), ("Tipo de cambio", "dolarapi, er-api", ())]):
    y = 186 + i * 66
    caja(800, y, 150, 58, "ext", t, [s], lg, rx=29)
    linea([(690, y + 29), (798, y + 29)])

# verificador de cumplimiento del objetivo
caja(530, 330, 236, 86, "es", "Verificador del objetivo",
     ["¿se cumplió el objetivo?", "sí: devuelve la salida", "no: otra vuelta del bucle"])
linea([(516, 372), (528, 372)])
linea([(600, 416), (600, 446), (300, 446), (300, 408)], "no", (445, 441))

# memoria: la trayectoria del bucle
caja(32, 430, 170, 74, "cod", "Memoria", ["la trayectoria del bucle:", "razonamientos, tools", "y observaciones"])

# salida: la misma
linea([(700, 416), (700, 520), (700, 548)], "sí", (708, 470))
caja(520, 550, 260, 66, "es", "Salida: hipótesis rankeadas", ["«Conviene importar N unidades de X", "de 1688 a $A y venderlo a $B a…»"], igual=True)
o.append('<rect x="810" y="564" width="104" height="38" rx="19" fill="#fff" stroke="#222" stroke-width="1.5"/>')
texto(862, 587, "Usuario", 12, 700, ancla="middle")
linea([(780, 583), (808, 583)])

# leyenda
x, ly = 20, H - 22
for k, t in (("prompt", "instrucciones"), ("llm", "modelo"), ("cod", "código"), ("tool", "herramienta"), ("ext", "afuera del agente")):
    bg, fg = C[k]
    o.append(f'<rect x="{x}" y="{ly}" width="28" height="16" rx="4" fill="{bg}" stroke="{fg}"/>')
    texto(x + 36, ly + 12, t, 11.5)
    x += 36 + len(t) * 6.4 + 24
texto(x, ly + 12, "= Workflow", 11.5, 700, IGUAL)
texto(x + 74, ly + 12, "igual que en el Patrón Workflow", 11.5)

TITULO, ALTO = "La ablación pendiente: ¿y si el modelo decide qué verificar?", 50
o[0] = o[0].replace(f'viewBox="0 0 {W} {H}"', f'viewBox="0 0 {W} {H + ALTO}"')
o[2] = f'<rect width="{W}" height="{H + ALTO}" fill="#fff"/>'
o.insert(3, f'<text x="{W / 2}" y="34" text-anchor="middle" font-size="22" font-weight="700">{E(TITULO)}</text><g transform="translate(0,{ALTO})">')
o.append("</g></svg>")
Path(__file__).resolve().parent.parent.joinpath("docs/react.svg").write_text("\n".join(o), encoding="utf-8")
