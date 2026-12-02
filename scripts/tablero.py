"""Arma la página de resultados: el ranking de oportunidades y, por grupo identificable, su lienzo
de propuesta de valor (Value Proposition Canvas, Osterwalder et al. 2014): a la derecha el perfil
del cliente (trabajos, dolores, ganancias) y a la izquierda el mapa de valor (productos, aliviadores
de dolores, creadores de ganancias), enfrentados como en el lienzo original.

    python scripts/tablero.py escala_dev salida.html
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
e = html.escape


def pesos(n) -> str:
    return "$" + f"{round(n):,}".replace(",", ".")


def lienzo(s: dict, estados: dict) -> str:
    l = s["lienzo"]
    prods = s["productos"]

    def perfil(parte, sigla, titulo):
        items = "".join(f'<li><b>{sigla}{n + 1}</b> {e(i["texto"])} <span class="n">{len(i["personas"])} {"persona" if len(i["personas"]) == 1 else "personas"}</span></li>'
                        for n, i in enumerate(l[parte]))
        return f'<section class="z {parte}"><h4>{titulo}</h4><ul>{items}</ul></section>'

    def mapa(campo, parte, sigla, titulo, clase):
        filas = []
        for n, i in enumerate(l[parte]):
            quienes = [f"P{k + 1}" for k, p in enumerate(prods) if n in (p.get(campo) or [])]
            if quienes:
                filas.append(f'<li><b>{sigla}{n + 1}</b> {e(i["texto"])} <span class="n">← {", ".join(quienes)}</span></li>')
        sin = len(l[parte]) - len(filas)
        nota = f'<p class="n">{sin} sin cubrir</p>' if sin else ""
        return f'<section class="z {clase}"><h4>{titulo}</h4><ul>{"".join(filas)}</ul>{nota}</section>'

    productos = "".join(
        f'<li><b>P{k + 1}</b> {e(p["producto"])} <span class="chip {estados.get(p["id"], ("", ""))[0]}">{e(estados.get(p["id"], ("", "sin evaluar"))[1])}</span>'
        f'<details><summary>cómo lo resuelve</summary><p>{e(p["como"])}</p></details></li>' for k, p in enumerate(prods))
    return f'''<article class="grupo" id="{s["id"]}">
<header><span class="id">{s["id"]} · {s["personas_del_grupo"]} personas</span>
<h3>{e(s["grupo"].strip().rstrip("."))} <em>que quiere</em> {e(s["quiere"].strip().rstrip("."))} <em>pero</em> {e(s["problema"].strip().rstrip("."))}.</h3></header>
<div class="vpc">
 <div class="mapa"><div class="rot">Mapa de valor</div>
  <section class="z productos"><h4>Productos y servicios</h4><ul>{productos}</ul></section>
  {mapa("crea", "gains", "G", "Creadores de ganancias", "gains")}
  {mapa("alivia", "pains", "D", "Aliviadores de dolores", "pains")}
 </div>
 <div class="encaje" aria-hidden="true">⇄</div>
 <div class="perfil"><div class="rot">Perfil del cliente</div>
  {perfil("gains", "G", "Ganancias")}
  {perfil("jobs", "T", "Trabajos del cliente")}
  {perfil("pains", "D", "Dolores")}
 </div>
</div></article>'''


def pagina(particion: str) -> str:
    emp = json.loads((RAIZ / f"data/serendipia/emprender_{particion}.json").read_text(encoding="utf-8"))
    hip = json.loads((RAIZ / f"data/serendipia/hipotesis_{particion}.json").read_text(encoding="utf-8"))
    filas = {p["id"]: p for g in hip["grupos"] for p in g["productos"]}
    estados = {i: ("ok" if p["estado"] == "hipótesis" else "falta" if p["estado"] == "falta dato" else "no",
                   "hipótesis" if p["estado"] == "hipótesis" else f'{p["estado"]} · {p["en"]}') for i, p in filas.items()}
    segmentos = {s["id"]: s for s in emp["segmentos"] if s.get("comparten") and s.get("productos")}
    embudo = {}
    for p in filas.values():
        clave = "hipótesis" if p["estado"] == "hipótesis" else f'{p["estado"]} en {p["en"]}'
        embudo[clave] = embudo.get(clave, 0) + 1
    ranking = []
    for n, h in enumerate(hip["ranking"], 1):
        p, s = filas[h["id"]], segmentos[h["grupo"]]
        o, v = p["evidencia"]["oportunidad"], p["evidencia"]["proveedor_1688"]
        x = v["ejemplo"]
        riesgos = "".join(f'<span class="chip falta">{e(r)}</span>' for r in o["riesgos"]) or '<span class="chip ok">sin alertas</span>'
        ranking.append(f'''<tr><td class="num">{n}</td>
<td><b>{e(p["producto"])}</b><br><a href="#{s["id"]}">{s["id"]}</a> · {e(s["grupo"].strip()[:110])}…
<details><summary>hipótesis completa</summary><p>{e(h["hipotesis"])}</p>
<p>En Mercado Libre se comparó con: {e(" · ".join(p["evidencia"]["mercado_libre"]["publicaciones_halladas"]))}.</p>
<p>En 1688: {v["mismo_producto"]} ofertas del mismo producto entre {v["ofertas_vistas"]} parecidas a la foto; p. ej. <a href="https://detail.1688.com/offer/{x["id"]}.html">oferta {x["id"]}</a> ({e(str(x.get("titulo") or ""))}), desde {x["minimo"]} unidades.</p></details></td>
<td class="num">{pesos(o["precio_ars"])}</td><td class="num">{pesos(o["costo_puesto_ars"])}</td><td class="num">{o["lote"]}</td>
<td class="num"><b>{pesos(o["ganancia_esperada_del_lote_ars"])}</b><br><span class="n">{o["retorno_esperado_pct"]}% sobre {pesos(o["inversion_ars"])}</span></td>
<td class="num">{round(o["probabilidad_de_superar_el_piso"] * 100)}%</td><td>{riesgos}</td></tr>''')
    c = hip.get("cambios") or {}
    orden = [h["grupo"] for h in hip["ranking"]]
    grupos = sorted(segmentos.values(), key=lambda s: (orden.index(s["id"]) if s["id"] in orden else 999, s["id"]))
    return PLANTILLA.format(
        resumen=" · ".join(f"<b>{v}</b> {e(k)}" for k, v in sorted(embudo.items(), key=lambda kv: kv[0])),
        cambio=f'Dólar oficial vendedor {pesos(c.get("ars_por_usd", 0))} · {c.get("cny_por_usd", "?")} yuanes por dólar ({e(str(c.get("fuente", "")))})',
        n_grupos=len(segmentos), n_productos=len(filas), n_hip=len(hip["ranking"]),
        ranking="".join(ranking) or '<tr><td colspan="8">Todavía no hay hipótesis.</td></tr>',
        lienzos="".join(lienzo(s, estados) for s in grupos))


PLANTILLA = '''<title>Oportunidades de importación</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;700&display=swap">
<style>
/* Tablero de trabajo: arriba el ranking que se escanea; abajo un lienzo por grupo, mapa de valor enfrentado al perfil del cliente. */
:root {{ --bg:#f3f5f8; --panel:#ffffff; --ink:#152238; --muted:#5b6880; --line:#d5dbe6; --accent:#1d4ed8;
  --gain:#0f7a55; --gain-bg:#e3f4ec; --pain:#b3261e; --pain-bg:#fbe9e7; --job:#1d4ed8; --job-bg:#e6edfd; --warn:#8a5a00; --warn-bg:#fdf1d3;
  --display:"Space Grotesk",system-ui,sans-serif; --body:"Inter",system-ui,sans-serif; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#0e1522; --panel:#162033; --ink:#e8edf6; --muted:#9aa7bd; --line:#2b3a55; --accent:#8fb2ff;
  --gain:#5fd3a4; --gain-bg:#12382b; --pain:#ff9a90; --pain-bg:#43201d; --job:#8fb2ff; --job-bg:#1b2c50; --warn:#f2c35b; --warn-bg:#3d3012; color-scheme:dark }} }}
:root[data-theme="dark"] {{ --bg:#0e1522; --panel:#162033; --ink:#e8edf6; --muted:#9aa7bd; --line:#2b3a55; --accent:#8fb2ff;
  --gain:#5fd3a4; --gain-bg:#12382b; --pain:#ff9a90; --pain-bg:#43201d; --job:#8fb2ff; --job-bg:#1b2c50; --warn:#f2c35b; --warn-bg:#3d3012; color-scheme:dark }}
body {{ background:var(--bg); color:var(--ink); font:14px/1.5 var(--body); }}
main {{ max-width:1240px; margin:0 auto; padding-block:28px 64px; padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px)); display:flex; flex-direction:column; gap:28px; }}
h1,h2,h3,h4 {{ font-family:var(--display); margin:0; text-wrap:balance; }}
h1 {{ font-size:28px; }} h2 {{ font-size:20px; }} h4 {{ font-size:12px; letter-spacing:.06em; text-transform:uppercase; }}
p {{ margin:0; }} a {{ color:var(--accent); }} .n {{ color:var(--muted); font-size:12px; }}
.lead {{ color:var(--muted); max-width:75ch; }}
.embudo {{ display:flex; flex-wrap:wrap; gap:6px 18px; color:var(--muted); }} .embudo b {{ color:var(--ink); font-variant-numeric:tabular-nums; }}
.tabla {{ overflow-x:auto; background:var(--panel); border:1px solid var(--line); border-radius:10px; }}
table {{ border-collapse:collapse; width:100%; min-width:860px; }}
th,td {{ padding:10px 12px; border-bottom:1px solid var(--line); text-align:left; vertical-align:top; }}
th {{ font:600 11px var(--body); letter-spacing:.05em; text-transform:uppercase; color:var(--muted); }}
tr:last-child td {{ border-bottom:0; }} .num {{ text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }}
details summary {{ cursor:pointer; color:var(--accent); font-size:12px; }} details p {{ margin-top:6px; max-width:80ch; }}
.chip {{ display:inline-block; font-size:11px; padding:1px 8px; border-radius:99px; margin:2px 4px 2px 0; background:var(--warn-bg); color:var(--warn); }}
.chip.ok {{ background:var(--gain-bg); color:var(--gain); }} .chip.no {{ background:var(--pain-bg); color:var(--pain); }} .chip.falta {{ background:var(--warn-bg); color:var(--warn); }}
.grupo {{ display:flex; flex-direction:column; gap:12px; padding-top:20px; border-top:1px solid var(--line); }}
.grupo .id {{ font:600 11px var(--body); letter-spacing:.05em; color:var(--muted); }}
.grupo h3 {{ font-size:16px; font-weight:500; max-width:95ch; }} .grupo h3 em {{ font-style:normal; font-weight:700; color:var(--accent); }}
.vpc {{ display:grid; grid-template-columns:minmax(0,1fr) auto minmax(0,1fr); gap:10px; align-items:stretch; }}
.mapa,.perfil {{ position:relative; display:grid; gap:8px; padding:26px 12px 12px; background:var(--panel); border:2px solid var(--ink); min-width:0; }}
.mapa {{ grid-template-columns:minmax(0,1fr) minmax(0,1fr); grid-template-areas:"productos gains" "productos pains"; border-radius:6px; }}
.perfil {{ grid-template-columns:minmax(0,1fr) minmax(0,1fr); grid-template-areas:"gains jobs" "pains jobs"; border-radius:42px; padding-inline:22px; }}
.rot {{ position:absolute; top:6px; left:14px; font:700 11px var(--display); letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }}
.perfil .rot {{ left:26px; }}
.z {{ border-radius:8px; padding:10px; min-width:0; }} .z ul {{ margin:6px 0 0; padding:0; list-style:none; display:flex; flex-direction:column; gap:6px; }}
.z li {{ overflow-wrap:anywhere; }} .z b {{ font-variant-numeric:tabular-nums; }}
.productos {{ grid-area:productos; background:var(--bg); }} .gains {{ grid-area:gains; background:var(--gain-bg); }} .gains h4,.gains b {{ color:var(--gain); }}
.pains {{ grid-area:pains; background:var(--pain-bg); }} .pains h4,.pains b {{ color:var(--pain); }}
.jobs {{ grid-area:jobs; background:var(--job-bg); }} .jobs h4,.jobs b {{ color:var(--job); }}
.encaje {{ align-self:center; font-size:22px; color:var(--muted); }}
@media (max-width:900px) {{ .vpc {{ grid-template-columns:minmax(0,1fr); }} .encaje {{ justify-self:center; transform:rotate(90deg); }}
  .mapa,.perfil {{ grid-template-columns:minmax(0,1fr); grid-template-areas:"productos" "gains" "pains"; }} .perfil {{ grid-template-areas:"gains" "pains" "jobs"; border-radius:28px; }} }}
footer {{ color:var(--muted); font-size:12px; max-width:90ch; }}
</style>
<main>
<header style="display:flex;flex-direction:column;gap:8px">
<h1>Oportunidades de importación</h1>
<p class="lead">{n_grupos} grupos identificables de compradores de Mercado Libre, {n_productos} productos que resolverían su problema y {n_hip} hipótesis que pasaron los chequeos de un importador, ordenadas por ganancia esperada del primer lote ponderada por riesgo.</p>
<p class="embudo">{resumen}</p><p class="n">{cambio}</p>
</header>
<section style="display:flex;flex-direction:column;gap:10px"><h2>Ranking</h2>
<div class="tabla"><table><thead><tr><th>#</th><th>Producto y grupo</th><th class="num">Precio en ML</th><th class="num">Costo puesto</th><th class="num">Lote</th><th class="num">Ganancia esperada</th><th class="num">Supera el piso</th><th>Riesgos</th></tr></thead>
<tbody>{ranking}</tbody></table></div>
<p class="n">Ganancia esperada: estimación de tres puntos (optimista + 4 × base + pesimista) / 6 por unidad, por las unidades del lote. Supera el piso: probabilidad de que el margen neto pase la referencia del sector (5,19 %). Lote: lo que vendió el competidor típico, con tope de 1.000.</p></section>
<section style="display:flex;flex-direction:column;gap:18px"><h2>Lienzo de propuesta de valor por grupo</h2>
<p class="lead">T, D y G numeran los trabajos, dolores y ganancias que dijeron las personas del grupo. En el mapa de valor, cada dolor o ganancia lleva los productos (P) que lo alivian o lo crean.</p>
{lienzos}</section>
<footer>Estructura del lienzo: Value Proposition Canvas, de Strategyzer (Osterwalder, Pigneur, Bernarda y Smith, 2014). Datos: opiniones, preguntas y ventas de Mercado Libre; ofertas de 1688 buscadas por imagen.</footer>
</main>'''

if __name__ == "__main__":
    Path(sys.argv[2]).write_text(pagina(sys.argv[1]), encoding="utf-8")
