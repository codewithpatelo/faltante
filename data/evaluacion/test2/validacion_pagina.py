"""La página donde Patricio y Darío validan a ciegas las hipótesis de test (lee validacion.json).

Una pregunta por hipótesis: ¿lo propuesto, la publicación de Mercado Libre y las ofertas de 1688 son el
mismo producto? Es la medida 2 del prerregistro (vale la que los dos marcan que sí).

    python data/evaluacion/test2/validacion_pagina.py salida.html
"""
import html
import json
import sys
from pathlib import Path

AQUI = Path(__file__).parent
E = html.escape
OPCIONES = (("si", "Sí"), ("no", "No"), ("nose", "No sé"))


def foto(f):
    return f'<img src="data:{f["media_type"]};base64,{f["data"]}" alt="">' if f else '<div class="sinfoto">sin foto</div>'


def caso(c):
    ml = "".join(f'<figure>{foto(x["foto"])}<figcaption>${f"{x['precio'] or 0:,}".replace(",", ".")}<br>{E(x["titulo"] or "")}</figcaption></figure>'
                 for x in c["ml"])
    china = "".join(f'<figure>{foto(x["foto"])}<figcaption>¥{x["precio_cny"]}</figcaption></figure>' for x in c["o1688"])
    botones = "".join(f'<label><input type="radio" name="{c["n"]}" value="{v}"><span>{t}</span></label>' for v, t in OPCIONES)
    return f'''<section class="caso"><p class="n">{c["n"]}</p>
<p class="prop">{E(c["producto"])}</p>
<div class="lados"><div><p class="lado">Se vende en Mercado Libre</p><div class="fotos">{ml}</div></div>
<div><p class="lado">Se compra en China (1688)</p><div class="fotos">{china}</div></div></div>
<p class="q">¿Es todo el mismo producto?</p><div class="op">{botones}</div></section>'''


def main(destino):
    casos = json.loads((AQUI / "validacion.json").read_text(encoding="utf-8"))
    pagina = f'''<title>Validación de hipótesis</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
:root {{ --bg:#f6f5f1; --fg:#1d1c1a; --card:#fff; --line:#d9d6cd; --dim:#5d5a52; --acc:#1f5fbf; --sel:#e3ecfb }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#16171a; --fg:#ecebe7; --card:#1f2125; --line:#383b42; --dim:#a5a39c; --acc:#7fb0ff; --sel:#22324d; color-scheme:dark }} }}
:root[data-theme="dark"] {{ --bg:#16171a; --fg:#ecebe7; --card:#1f2125; --line:#383b42; --dim:#a5a39c; --acc:#7fb0ff; --sel:#22324d; color-scheme:dark }}
body {{ background:var(--bg); color:var(--fg); font:16px/1.45 system-ui,sans-serif; padding-block:24px; padding-left:max(16px,env(safe-area-inset-left,0px)); padding-right:max(16px,env(safe-area-inset-right,0px)) }}
main {{ max-width:980px; margin:0 auto }}
h1 {{ font-size:26px; margin:0 0 10px }} .intro {{ margin:0 0 8px; max-width:68ch }} .intro b {{ color:var(--acc) }}
.caso {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:18px; margin:18px 0 }}
.n {{ margin:0; font-size:13px; color:var(--dim) }} .prop {{ margin:2px 0 12px; font-size:20px; font-weight:600 }}
.lados {{ display:grid; grid-template-columns:1fr 1fr; gap:16px }} .lados > div {{ min-width:0 }}
@media (max-width:640px) {{ .lados {{ grid-template-columns:1fr }} }}
.lado {{ margin:0 0 6px; font-size:13px; font-weight:600; color:var(--dim); text-transform:uppercase; letter-spacing:.04em }}
.fotos {{ display:flex; flex-wrap:wrap; gap:10px }} figure {{ margin:0; width:140px; min-width:0 }}
figure img,.sinfoto {{ width:100%; aspect-ratio:1; object-fit:contain; background:#fff; border:1px solid var(--line); border-radius:8px }}
.sinfoto {{ display:grid; place-items:center; color:#777 }} figcaption {{ font-size:12px; color:var(--dim); margin-top:4px; overflow-wrap:anywhere }}
.q {{ margin:16px 0 8px; font-weight:600 }} .op {{ display:flex; gap:10px; flex-wrap:wrap }}
.op label {{ cursor:pointer }} .op input {{ position:absolute; opacity:0 }}
.op span {{ display:inline-block; padding:8px 22px; border:1px solid var(--line); border-radius:999px }}
.op input:checked + span {{ background:var(--sel); border-color:var(--acc); color:var(--acc); font-weight:600 }}
.op input:focus-visible + span {{ outline:2px solid var(--acc) }}
#res {{ position:sticky; bottom:0; background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px; display:flex; gap:12px; align-items:center; flex-wrap:wrap }}
#res textarea {{ flex:1 1 300px; min-width:0; height:48px; font:13px ui-monospace,monospace; background:var(--bg); color:var(--fg); border:1px solid var(--line); border-radius:6px }}
#res button {{ padding:8px 16px; border-radius:8px; border:0; background:var(--acc); color:var(--card); font-weight:600; cursor:pointer }}
</style>
<main><h1>¿Es el mismo producto?</h1>
<p class="intro">Cada caso es una idea de importación: comprar un producto en China y venderlo en Mercado Libre.</p>
<p class="intro">Mirá las fotos y respondé si son <b>todas el mismo producto</b> que el de arriba. La marca, el color o la caja pueden cambiar. Si las fotos no alcanzan para decidir, marcá <b>No sé</b>.</p>
<p class="intro">Respondé sin consultar a nadie. Al terminar, tocá <b>Copiar</b> y pegáselo a Claude.</p>
{"".join(caso(c) for c in casos)}
<div id="res"><b id="falta"></b><textarea id="t" readonly></textarea><button id="copiar" type="button">Copiar</button></div></main>
<script>
const total={len(casos)};
function act(){{const m=[...document.querySelectorAll('input:checked')].map(i=>i.name+'='+i.value);document.getElementById('t').value=m.join(' ');document.getElementById('falta').textContent=m.length+' de '+total;}}
document.addEventListener('change',act);act();
const t=document.getElementById('t');t.addEventListener('focus',()=>t.select());
document.getElementById('copiar').addEventListener('click',e=>{{const b=e.target;navigator.clipboard.writeText(t.value).then(()=>{{b.textContent='Copiado';setTimeout(()=>b.textContent='Copiar',1500)}}).catch(()=>{{t.focus();t.select()}});}});
</script>'''
    Path(destino).write_text(pagina, encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
