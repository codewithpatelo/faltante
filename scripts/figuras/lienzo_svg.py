"""El lienzo de propuesta de valor de un producto, dibujado como el de Strategyzer (mapa de valor
cuadrado a la izquierda, perfil del cliente circular a la derecha), en SVG para el README.

    python scripts/figuras/lienzo_svg.py escala_dev S019.P2 docs/lienzo_ejemplo.svg
"""
import html
import json
import sys
import textwrap
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ITEMS = 2           # ítems por zona: los que entran sin tocar los bordes
ANCHO = {"producto": 20, "alivia": 38, "crea": 38, "gains": 22, "pains": 24, "jobs": 19}   # caracteres por renglón de cada zona


def bloque(x, y, titulo, items, ancho, color):
    lineas = [f'<text x="{x}" y="{y}" font-weight="700" fill="{color}">{titulo}</text>']
    y += 8
    for it in items:
        for i, l in enumerate(textwrap.wrap(it, ancho)):
            y += 17
            lineas.append(f'<text x="{x + (0 if i == 0 else 10)}" y="{y}">{"• " if i == 0 else ""}{html.escape(l)}</text>')
        y += 5
    return "\n".join(lineas)


def main(particion, pid, destino):
    e = json.loads((RAIZ / f"data/serendipia/emprender_{particion}.json").read_text(encoding="utf-8"))
    s = next(s for s in e["segmentos"] if any(p["id"] == pid for p in s.get("productos") or []))
    p = next(p for p in s["productos"] if p["id"] == pid)
    L = s["lienzo"]
    de = lambda zona, idx: [L[zona][i]["texto"] for i in idx[:ITEMS]]
    alivia, crea = de("pains", p["alivia"]), de("gains", p["crea"])
    jobs = de("jobs", p.get("cumple") or [0]) + [j["texto"] for i, j in enumerate(L["jobs"]) if i not in (p.get("cumple") or [0])][:1]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 600" font-family="Helvetica, Arial, sans-serif" font-size="13" fill="#222">
<rect width="1200" height="600" fill="#fff"/>
<text x="40" y="34" font-size="17" font-weight="700">Mapa de valor</text>
<text x="1160" y="34" font-size="17" font-weight="700" text-anchor="end">Perfil del nicho</text>
<rect x="40" y="60" width="500" height="500" fill="#fafafa" stroke="#222" stroke-width="2"/>
<line x1="210" y1="60" x2="210" y2="560" stroke="#222" stroke-width="2"/>
<line x1="210" y1="310" x2="540" y2="310" stroke="#222" stroke-width="2"/>
<circle cx="900" cy="310" r="255" fill="#fafafa" stroke="#222" stroke-width="2"/>
<line x1="645" y1="310" x2="900" y2="310" stroke="#222" stroke-width="2"/>
<line x1="900" y1="310" x2="1046" y2="101" stroke="#222" stroke-width="2"/>
<line x1="900" y1="310" x2="1046" y2="519" stroke="#222" stroke-width="2"/>
<path d="M552 310 H630 M618 300 L632 310 L618 320" fill="none" stroke="#222" stroke-width="2"/>
<path d="M632 325 H554 M566 315 L552 325 L566 335" fill="none" stroke="#222" stroke-width="2" transform="translate(0,6)"/>
{bloque(52, 86, "Productos y servicios", [p["producto"]], ANCHO["producto"], "#222")}
{bloque(222, 86, "Creadores de ganancias", [p["como"].split(". ")[-1]], ANCHO["crea"], "#1a7f4b")}
{bloque(222, 336, "Aliviadores de dolores", [p["como"].split(". ")[0] + "."], ANCHO["alivia"], "#b3261e")}
{bloque(752, 150, "Ganancias", crea, ANCHO["gains"], "#1a7f4b")}
{bloque(752, 345, "Dolores", alivia, ANCHO["pains"], "#b3261e")}
{bloque(1000, 222, "Trabajos del nicho", jobs[:2], ANCHO["jobs"], "#222")}
<text x="600" y="590" text-anchor="middle" font-size="12" fill="#555">{html.escape(pid)} · {s["personas_del_grupo"]} personas de {len(s["busquedas"])} búsquedas · formato: Value Proposition Canvas (Strategyzer; Osterwalder et al., 2014)</text>
</svg>'''
    Path(destino).write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:4])
