"""Íconos de las fuentes y modelos para los diagramas: el logo de docs/logos/ si está, si no uno genérico."""
import base64
from pathlib import Path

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
