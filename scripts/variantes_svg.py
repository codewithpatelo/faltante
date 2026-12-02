"""Dibuja docs/variantes.svg: un diagrama de arquitectura por patrón comparado en test.
Cada fila: la entrada que viene de afuera, el agente (recuadro punteado: lo que es código de este
repo), la salida que devuelve y los servicios externos a los que llama por API.

    python scripts/variantes_svg.py
"""
import html
from pathlib import Path

from iconos import icono

W, H = 1500, 950
E = html.escape
C = {"prompt": ("#f1e8fd", "#6d28d9"), "llm": ("#e6edfd", "#1d4ed8"), "cod": ("#eef0f3", "#4b5563"),
     "tool": ("#fdeedd", "#b45309"), "ext": ("#fff8e6", "#8a6a00"), "es": ("#ffffff", "#222")}
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif" font-size="12" fill="#1d1c1a">',
     '<defs><marker id="f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#444"/></marker></defs>',
     f'<rect width="{W}" height="{H}" fill="#fff"/>']


def rect(x, y, w, h, k, rx=10, punteado=False):
    bg, fg = C[k]
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{bg}" stroke="{fg}" stroke-width="1.5"'
             + (' stroke-dasharray="6 4"' if punteado else "") + "/>")


def texto(x, y, t, tam=12, peso=400, color="#1d1c1a", ancla="start", mono=False):
    fam = ' font-family="Menlo, monospace"' if mono else ""
    o.append(f'<text x="{x}" y="{y}" font-size="{tam}" font-weight="{peso}" fill="{color}" text-anchor="{ancla}"{fam}>{E(t)}</text>')


def caja(x, y, w, h, k, titulo, lineas, logos=(), mono=False, punteado=False):
    rect(x, y, w, h, k, punteado=punteado)
    texto(x + 12, y + 22, titulo, 12.5, 700)
    xi = x + w - 8
    for lg in reversed(logos):
        xi -= 20
        o.append(icono(lg, xi, y + 8, 16))
    for i, l in enumerate(lineas):
        texto(x + 12, y + 42 + i * 16, l, 11, color=C[k][1], mono=mono and i > 0)


def flecha(puntos, rotulo="", rx=0, ry=0, punteada=False):
    d = "M" + " L".join(f"{a} {b}" for a, b in puntos)
    o.append(f'<path d="{d}" fill="none" stroke="#444" stroke-width="1.4" marker-end="url(#f)"' + (' stroke-dasharray="5 4"' if punteada else "") + "/>")
    if rotulo:
        texto(rx, ry, rotulo, 10.5, color="#555")


def agente(x, y, w, h, titulo, sub):
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="#fcfcfa" stroke="#222" stroke-width="2" stroke-dasharray="9 5"/>')
    texto(x + 18, y + 28, titulo, 17, 700)
    texto(x + 18, y + 47, sub, 11.5, color="#555")


def entrada(y, lineas):
    rect(20, y, 210, 30 + 16 * len(lineas), "ext")
    o.append(icono("ml", 32, y + 9, 18))
    texto(56, y + 23, "Entrada, de afuera", 12.5, 700)
    for i, l in enumerate(lineas):
        texto(32, y + 44 + i * 16, l, 11, color="#5c4700")


def salida(y, x_desde, y_flecha):
    rect(1270, y, 210, 126, "es")
    texto(1282, y + 22, "Salida", 12.5, 700)
    for i, l in enumerate(["hipótesis ordenadas por", "ganancia esperada ×", "probabilidad de superar", "el margen: «Conviene", "importar N unidades de X…»"]):
        texto(1282, y + 42 + i * 16, l, 11, color="#444")
    flecha([(x_desde, y_flecha), (1268, y_flecha)])
    o.append(f'<rect x="1300" y="{y + 160}" width="150" height="36" rx="18" fill="#fff" stroke="#222" stroke-width="1.5"/>')
    texto(1375, y + 183, "Usuario: importador", 11.5, 700, ancla="middle")
    flecha([(1375, y + 126), (1375, y + 158)])


def externo(cx, y, titulo, sub, logos):
    rect(cx - 78, y, 156, 50, "ext", rx=25)
    xi = cx - 64
    for k in logos:
        o.append(icono(k, xi, y + 16, 18))
        xi += 21
    texto(xi + 3, y + 22, titulo, 11.5, 700)
    texto(xi + 3, y + 38, sub, 10, color="#555")


# ================= Patrón Workflow =================
agente(250, 14, 1000, 470, "Patrón Workflow", "El agente es el código de harness/: ejecuta 10 pasos en orden, valida cada salida del modelo y reintenta")
entrada(120, ["Capturado de Mercado Libre", "con un navegador, antes", "de correr:", "43.900 opiniones y", "preguntas, y las búsquedas", "de 136 productos;", "reseñas de los líderes", "(las usa el paso 9)"])
flecha([(230, 190), (268, 190)])
rect(270, 74, 960, 236, "cod", rx=8)
texto(284, 96, "Orquestador (emprender.py, emparejar.py, converger.py)", 12.5, 700)
pasos = [("Divergente: abrir posibilidades", [("1 Leer personas", "leer_personas", "prompt"), ("2 Agrupar", "embeddings y Ward", "cod"),
                                          ("3 Armar lienzo", "armar_lienzo", "prompt"), ("4 Proponer productos", "proponer_productos", "prompt"),
                                          ("5 Régimen", "chequear_restricciones", "prompt")]),
         ("Convergente: seis chequeos de un importador", [("6 Qué compite", "juzgar_equivalencia", "prompt"), ("7 Buscar en 1688", "tool: proveedores.py", "tool"),
                                          ("8 ¿Mismo producto?", "mismo_producto", "prompt"), ("9 Chequeos y margen", "código", "cod"),
                                          ("10 Valor y ranking", "código", "cod")])]
for f, (rot, fila) in enumerate(pasos):
    yf = 128 + f * 92
    texto(284, yf - 8, rot, 11, 700, "#444")
    for i, (t, s, k) in enumerate(fila):
        xc = 284 + i * 188
        rect(xc, yf, 168, 48, k, rx=6)
        texto(xc + 84, yf + 20, t, 11.5, 700, ancla="middle")
        texto(xc + 84, yf + 37, s, 10, color=C[k][1], ancla="middle", mono=k == "prompt")
        if i < 4:
            flecha([(xc + 168, yf + 24), (xc + 186, yf + 24)])
flecha([(1124, 176), (1124, 192), (368, 192), (368, 218)])
salida(120, 1230, 190)
# componentes del harness
yc = 340
caja(270, yc, 230, 126, "prompt", "Skills (6 archivos)", ["prompts que el orquestador carga:", "skills/<nombre>/SKILL.md"], mono=True)
caja(520, yc, 260, 126, "tool", "Tools (harness/proveedores.py)", ["búsqueda por imagen en 1688", "tipo de cambio del día", "las llama el orquestador, no", "el modelo"])
caja(800, yc, 260, 126, "llm", "Cliente de modelos (modelo.py)", ["DeepSeek Flash: pasos 1, 3, 4 y 5", "Claude Haiku: paso 6", "Claude Sonnet, con fotos: paso 8", "reintenta si la respuesta falla"], ("ds", "cl"))
caja(1080, yc, 150, 126, "cod", "Estado (data/)", ["salida de cada paso", "traza de cada", "llamada: tokens,", "USD y segundos"])
for x in (385, 650, 930, 1155):
    flecha([(x, 310), (x, yc - 2)], punteada=True)
# servicios externos
ye = 506
texto(270, ye + 22, "Servicios externos", 12.5, 700, C["ext"][1])
texto(270, ye + 38, "(por API)", 11, color=C["ext"][1])
externo(570, ye, "1688", "vía Apify", ["f", "ap"])
externo(730, ye, "Tipo de cambio", "dolarapi, er-api", [])
externo(890, ye, "DeepSeek", "API", ["ds"])
externo(1050, ye, "Anthropic", "API de Claude", ["cl"])
for x1, x2 in ((570, 570), (730, 730), (890, 890), (1040, 1050)):
    flecha([(x1, yc + 126), (x2, ye - 2)], punteada=True)

# ================= Patrón One-Shot =================
Y = 600
agente(250, Y, 1000, 200, "Patrón One-Shot", "El agente es data/evaluacion/test2/de_una.py: arma un prompt y hace una sola llamada; sin pasos, skills, tools ni estado")
entrada(Y + 66, ["Las mismas opiniones,", "preguntas y búsquedas", "de Mercado Libre;", "sin reseñas"])
flecha([(230, Y + 116), (268, Y + 116)])
caja(270, Y + 66, 520, 116, "prompt", "Prompt único (de_una.md)",
     ["el objetivo y la entrada completa (535 mil tokens)", "los mismos 10 pasos, descriptos en texto", "el mismo formato de salida",
      "«no tenés datos de 1688 ni las reseñas: estimalos»"])
flecha([(790, Y + 124), (818, Y + 124)])
caja(820, Y + 66, 410, 116, "llm", "Una llamada al modelo", ["DeepSeek Flash, razonando", "devuelve directamente las hipótesis finales"], ("ds",))
salida(Y + 66, 1230, Y + 124)
externo(1025, Y + 822 - Y, "DeepSeek", "API", ["ds"])
flecha([(1025, Y + 182), (1025, 820)], punteada=True)

# leyenda
ly = H - 30
x = 20
for k, t in (("prompt", "prompt o skill"), ("llm", "llamada a un modelo"), ("cod", "código"), ("tool", "tool"), ("ext", "de afuera")):
    rect(x, ly, 30, 18, k, rx=5)
    texto(x + 38, ly + 13, t, 11.5)
    x += 38 + len(t) * 6.6 + 30
o.append(f'<rect x="{x}" y="{ly}" width="30" height="18" rx="5" fill="none" stroke="#222" stroke-width="2" stroke-dasharray="6 4"/>')
texto(x + 38, ly + 13, "el agente (código de este repo)", 11.5)
x += 260
o.append(f'<path d="M{x} {ly + 9} L{x + 36} {ly + 9}" stroke="#444" stroke-dasharray="5 4"/>')
texto(x + 44, ly + 13, "usa o llama", 11.5)
o.append("</svg>")
Path(__file__).resolve().parent.parent.joinpath("docs/variantes.svg").write_text("\n".join(o), encoding="utf-8")
