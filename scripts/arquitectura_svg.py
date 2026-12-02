"""Dibuja docs/arquitectura.svg: la parte divergente como cono que abre y la convergente como embudo.
Los íconos son genéricos (bolsa, fábrica, chip, código). Para usar logos propios, poné en docs/logos/
un PNG o SVG por fuente con estos nombres: mercadolibre, 1688, deepseek, claude (p. ej.
docs/logos/claude.png) y volvé a correrlo: cada archivo que encuentre reemplaza su ícono.

    python scripts/arquitectura_svg.py
"""
import base64
import html
from pathlib import Path
W,H=1130,690; CX=560
T={"llm":("#e6edfd","#1d4ed8"),"cod":("#eef0f3","#4b5563"),"cla":("#f1e8fd","#6d28d9"),"api":("#fdeedd","#b45309")}
div=[("1 · Personas","cada texto: qué quiere, qué le duele, qué gana","llm","DeepSeek Flash + guardrail","8.585 personas"),
     ("2 · Grupos identificables","por el problema que comparten, no por el producto que compraron","cod","código (embeddings + Ward)","62 grupos"),
     ("3 · Lienzo de propuesta de valor","«‹grupo› que quiere ‹hacer› pero ‹problema›»: trabajos, dolores y ganancias","llm","DeepSeek Flash + guardrail","43 lienzos"),
     ("4 · Productos sustitutos","de 3 a 6 por grupo, de 2 categorías o más: qué dolores alivian y qué ganancias crean","llm","DeepSeek Flash + guardrail","224 productos")]
con=[("1 · ¿Se puede traer?","régimen de importación: prohibido, con trámite o libre","llm","DeepSeek Flash",""),
     ("2 · ¿Se paga por resolver el problema?","ventas de los líderes de todos los productos del grupo","cod","código",""),
     ("3 · ¿Hay lugar?","ventas repartidas (HHI) y líderes con menos de 500 reseñas","cla","Claude Haiku: qué compite","descarta 123"),
     ("4 · ¿Está en 1688?","búsqueda por imagen en 1688 con la foto de los líderes de Mercado Libre","api","Apify + Claude Sonnet","descarta 15"),
     ("5 · ¿La demanda cubre el pedido mínimo?","escalones de cantidad del proveedor","cod","código",""),
     ("6 · ¿Deja plata?","costo puesto, con dólar y yuan de API","cod","código","descarta 77")]
BH=46; Y0=78; WMIN,WMAX,WFIN=330,760,300
ym=Y0+4*BH; yf=ym+6*BH
def ancho(y):
    return WMIN+(WMAX-WMIN)*(y-Y0)/(ym-Y0) if y<=ym else WMAX+(WFIN-WMAX)*(y-ym)/(yf-ym)
ICO={"ml":"#c98a00","f":"#b45309","ap":"#1f7a4d","ds":"#1d4ed8","cl":"#6d28d9","cod":"#4b5563"}
LOGOS={"ml":"mercadolibre","f":"1688","ap":"apify","ds":"deepseek","cl":"claude"}
def logo(k):
    for ext,tipo in ((".svg","image/svg+xml"),(".png","image/png")):
        f=Path(__file__).resolve().parent.parent/"docs/logos"/(LOGOS.get(k,"-")+ext)
        if f.exists():
            return f"data:{tipo};base64,"+base64.b64encode(f.read_bytes()).decode()
def icono(k,x,y,s=16):
    if logo(k):
        return f'<image href="{logo(k)}" x="{x}" y="{y}" width="{s}" height="{s}" preserveAspectRatio="xMidYMid meet"/>'
    c=ICO[k]; g=f'<g transform="translate({x},{y}) scale({s/16})" fill="none" stroke="{c}" stroke-width="1.6" stroke-linejoin="round">'
    if k=="ml":   # bolsa de compras
        g+='<path d="M3 5h10l-1 10H4z" fill="'+c+'" fill-opacity=".18"/><path d="M6 6V4a2 2 0 0 1 4 0v2"/>'
    elif k=="f":  # fábrica
        g+='<path d="M1 15V7l4 3V7l4 3V7l4 3V2h2v13z" fill="'+c+'" fill-opacity=".18"/>'
    elif k=="ap":  # lupa
        g+='<circle cx="7" cy="7" r="5" fill="'+c+'" fill-opacity=".18"/><path d="M11 11l4 4"/>'
    elif k in("ds","cl"):  # chip
        g+='<rect x="4" y="4" width="8" height="8" rx="1" fill="'+c+'" fill-opacity=".18"/><path d="M6 1v3M10 1v3M6 12v3M10 12v3M1 6h3M1 10h3M12 6h3M12 10h3"/>'
    else:         # código
        g+='<path d="M5 4L1 8l4 4M11 4l4 4-4 4M9 3L7 13"/>'
    return g+'</g>'
QUIEN={"llm":"ds","cod":"cod","cla":"cl","api":"ap"}
o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif" font-size="13" fill="#1d1c1a">',
   '<defs><marker id="f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#333"/></marker></defs>',
   f'<rect width="{W}" height="{H}" fill="#fff"/>']
for i,(t,d,k,q,n) in enumerate(div+con):
    y=Y0+i*BH; a,b=ancho(y),ancho(y+BH); bg,fg=T[k]
    o.append(f'<polygon points="{CX-a/2:.0f},{y} {CX+a/2:.0f},{y} {CX+b/2:.0f},{y+BH} {CX-b/2:.0f},{y+BH}" fill="{bg}" stroke="#fff" stroke-width="2"/>')
    o.append(f'<text x="{CX}" y="{y+19}" text-anchor="middle" font-weight="700">{html.escape(t)}</text>')
    if "1688" in t: o.append(icono("f",CX+68,y+6,16))
    o.append(f'<text class="d" data-w="{min(a,b):.0f}" x="{CX}" y="{y+36}" text-anchor="middle" font-size="11.5">{html.escape(d)}</text>')
    o.append(icono(QUIEN[k],CX+386,y+7,15))
    o.append(f'<text x="{CX+408}" y="{y+19}" font-size="11.5" font-weight="700" fill="{fg}">{html.escape(q)}</text>')
    if n:
        rojo=n.startswith("descarta")
        o.append(f'<text x="{CX+408}" y="{y+36}" font-size="11.5" fill="{"#b3261e" if rojo else "#444"}">{"✗ " if rojo else ""}{html.escape(n)}</text>')
o.append(f'<text x="10" y="{Y0+60}" font-size="15" font-weight="700" fill="#444">DIVERGENTE</text><text x="10" y="{Y0+78}" font-size="12" fill="#666">abrir: del dato</text><text x="10" y="{Y0+93}" font-size="12" fill="#666">a los productos</text>')
o.append(f'<text x="10" y="{ym+185}" font-size="15" font-weight="700" fill="#444">CONVERGENTE</text><text x="10" y="{ym+203}" font-size="12" fill="#666">supuestos fatales,</text><text x="10" y="{ym+218}" font-size="12" fill="#666">de barato a caro</text>')
def caja(x,y,w,h,t,ls):
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#fff" stroke="#222" stroke-width="1.5"/><text x="{x+w/2}" y="{y+19}" text-anchor="middle" font-weight="700">{t}</text>')
    for j,l in enumerate(ls): o.append(f'<text x="{x+w/2}" y="{y+36+j*15}" text-anchor="middle" font-size="11.5">{html.escape(l)}</text>')
caja(CX-170,8,340,44,"Votos con las manos",["43.900 opiniones y preguntas de Mercado Libre"])
o.append(icono("ml",CX-160,13,18))
o.append(f'<path d="M{CX} 52 V{Y0-3}" stroke="#333" stroke-width="1.5" marker-end="url(#f)"/>')
caja(2,ym-34,162,68,"Votos con los pies",["+N vendidos, precios y","reseñas en Mercado Libre"])
o.append(icono("ml",7,ym-30,14))
o.append(f'<path d="M164 {ym} H{CX-WMAX/2-3}" stroke="#333" stroke-width="1.5" marker-end="url(#f)"/>')
o.append(f'<path d="M{CX} {yf} V{yf+21}" stroke="#333" stroke-width="1.5" marker-end="url(#f)"/>')
caja(CX-330,yf+24,660,46,"9 hipótesis, rankeadas por ganancia esperada × probabilidad",["«Conviene importar N unidades de X de 1688 a $A puestas en Argentina y venderlo a $B a ‹grupo›…», en pesos"])
ley=[("ml","Mercado Libre: los datos"),("f","1688: proveedores"),("ap","Apify: busca en 1688"),("ds","DeepSeek Flash: propone"),("cl","Claude: juzga"),("cod","código: cuenta y calcula")]
xl=30
for k,txt in ley:
    o.append(icono(k,xl,H-48,15)); o.append(f'<text x="{xl+21}" y="{H-36}" font-size="11.5" fill="{ICO[k]}" font-weight="700">{html.escape(txt)}</text>'); xl+=len(txt)*6.25+46
o.append(f'<text x="{CX+50}" y="{H-8}" text-anchor="middle" font-size="11.5" fill="#555">Cantidades de la corrida de test (2/12/2026). El modelo que propone (DeepSeek) nunca es el que evalúa (Claude); contar y calcular costos lo hace el código.</text>')
o.append('</svg>')
open('docs/arquitectura.svg','w').write("\n".join(o))
