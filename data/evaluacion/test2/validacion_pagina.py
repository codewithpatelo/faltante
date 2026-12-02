"""La página donde Patricio y Darío validan a ciegas las hipótesis de test (lee validacion.json).

    python data/evaluacion/test2/validacion_pagina.py salida.html
"""
import html
import json
import sys
from pathlib import Path

AQUI = Path(__file__).parent
E = html.escape


def foto(f):
    return f'<img src="data:{f["media_type"]};base64,{f["data"]}" alt="">' if f else '<div class="sinfoto">sin foto</div>'


def caso(c):
    ml = "".join(f'<figure>{foto(x["foto"])}<figcaption><b>Mercado Libre</b> · ${f"{x['precio'] or 0:,}".replace(",", ".")}<br>{E(x["titulo"] or "")}</figcaption></figure>'
                 for x in c["ml"])
    o = "".join(f'<figure>{foto(x["foto"])}<figcaption><b>1688</b> · ¥{x["precio_cny"]}<br>{E(x["titulo"])}</figcaption></figure>' for x in c["o1688"])
    def pregunta(letra, texto):
        return (f'<fieldset><legend>{c["n"]}{letra}. {texto}</legend>' +
                "".join(f'<label><input type="radio" name="{c["n"]}{letra}" value="{v}"> {v}</label>' for v in ("si", "no", "nose")) + "</fieldset>")
    return f'''<section class="caso"><h2>{c["n"]}</h2>
<p class="prop"><b>Lo propuesto:</b> {E(c["producto"])}</p><p class="como">{E(c["como"] or "")}</p>
<p class="para"><b>Para:</b> {E(c["para"])}</p>
<div class="fotos">{ml}{o}</div>
{pregunta("a", "¿Las ofertas de 1688 son el mismo producto que la publicación de Mercado Libre?")}
{pregunta("b", "¿Eso que se compara es lo propuesto?")}</section>'''


def main(destino):
    casos = json.loads((AQUI / "validacion.json").read_text(encoding="utf-8"))
    pagina = f'''<title>Validación de hipótesis</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
:root {{ --bg:#f6f5f1; --fg:#1d1c1a; --card:#fff; --line:#d9d6cd; --dim:#5d5a52; --acc:#1f5fbf }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#16171a; --fg:#ecebe7; --card:#1f2125; --line:#383b42; --dim:#a5a39c; --acc:#7fb0ff; color-scheme:dark }} }}
:root[data-theme="dark"] {{ --bg:#16171a; --fg:#ecebe7; --card:#1f2125; --line:#383b42; --dim:#a5a39c; --acc:#7fb0ff; color-scheme:dark }}
body {{ background:var(--bg); color:var(--fg); font:15px/1.45 system-ui,sans-serif; padding-block:24px; padding-left:max(16px,env(safe-area-inset-left,0px)); padding-right:max(16px,env(safe-area-inset-right,0px)) }}
main {{ max-width:980px; margin:0 auto }}
h1 {{ font-size:24px; margin:0 0 8px }} .intro {{ color:var(--dim); margin:0 0 20px }}
.caso {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px; margin:0 0 18px }}
.caso h2 {{ margin:0 0 6px; font-size:18px; color:var(--acc) }} .caso p {{ margin:4px 0 }} .como,.para {{ color:var(--dim); font-size:14px }}
.fotos {{ display:flex; flex-wrap:wrap; gap:12px; margin:12px 0 }} figure {{ margin:0; width:210px; min-width:0 }}
figure img,.sinfoto {{ width:100%; aspect-ratio:1; object-fit:contain; background:#fff; border:1px solid var(--line); border-radius:6px }}
.sinfoto {{ display:grid; place-items:center; color:#777 }} figcaption {{ font-size:12px; color:var(--dim); margin-top:4px; overflow-wrap:anywhere }}
fieldset {{ border:0; padding:0; margin:10px 0 0 }} legend {{ font-weight:600; padding:0 }} label {{ margin-right:16px }}
#res {{ position:sticky; bottom:0; background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px }}
#res textarea {{ width:100%; box-sizing:border-box; height:64px; font:13px ui-monospace,monospace; background:var(--bg); color:var(--fg); border:1px solid var(--line); border-radius:6px }}
</style>
<main><h1>Validación de hipótesis de importación</h1>
<p class="intro">{len(casos)} hipótesis de dos sistemas, mezcladas; no se dice de cuál es cada una. Marcá las dos preguntas de cada una y pegale a Claude el texto del recuadro de abajo. Cada uno responde por separado, sin consultar al otro.</p>
{"".join(caso(c) for c in casos)}
<div id="res"><b>Tus respuestas</b> (copiá este texto): <span id="falta"></span><textarea id="t" readonly></textarea></div></main>
<script>
const total={2 * len(casos)};
function act(){{const m=[...document.querySelectorAll('input:checked')].map(i=>i.name+'='+i.value);document.getElementById('t').value=m.join(' ');document.getElementById('falta').textContent=m.length+' de '+total;}}
document.addEventListener('change',act);act();document.getElementById('t').addEventListener('focus',e=>e.target.select());
</script>'''
    Path(destino).write_text(pagina, encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
