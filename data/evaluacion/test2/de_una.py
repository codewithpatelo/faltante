"""Baseline de la corrida de test: un solo prompt (de_una.md). Se le da el input (las voces de un
producto ancla y lo que se ofrece en su búsqueda) y se le pide el output (qué importar, para quién
y por qué), sin pasos, sin criterios y sin lienzo. Va uno por producto ancla porque las 22.155 voces
de test no entran en una llamada. Lo que responde es su recomendación final; después se mide con
los mismos datos que al programa (harness/converger.py), que acá es instrumento y no parte del baseline.

Guarda data/serendipia/emprender_<particion>_de_una.json con la forma que lee harness/converger.py.

    DEEPSEEK_API_KEY=... python data/evaluacion/test2/de_una.py escala_test
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent.parent.parent))
from harness.converger import capturas  # noqa: E402
from harness.emprender import CHINO, REGIMENES  # noqa: E402
from harness.modelo import clientes, con_reintento, costos, en_paralelo  # noqa: E402
from harness.voces import RAIZ, los_mas_informativos, productos, textos_con_id  # noqa: E402

OPINIONES_QUE_LEE = 60          # las más informativas de cada producto, además de todas las preguntas
PUBLICACIONES_QUE_VE = 30       # de la búsqueda del producto
MAX_PRODUCTOS = 3


def errores(d: dict) -> list[str]:
    ps = d.get("productos")
    if not isinstance(ps, list) or len(ps) > MAX_PRODUCTOS:
        return [f"`productos` tiene que ser una lista de 0 a {MAX_PRODUCTOS}"]
    malos = []
    for n, p in enumerate(ps):
        if not all(str(p.get(c, "")).strip() for c in ("grupo", "quiere", "problema", "producto", "como", "busqueda_ml", "busqueda_1688")):
            malos.append(f"productos[{n}]: falta algún campo de texto")
        if not CHINO.search(str(p.get("busqueda_1688", ""))):
            malos.append(f"productos[{n}]: busqueda_1688 tiene que estar en chino")
        if not all(isinstance(p.get(c), (int, float)) and p[c] > 0 for c in ("largo_cm", "ancho_cm", "alto_cm")):
            malos.append(f"productos[{n}]: faltan las medidas en cm")
        if p.get("regimen") not in REGIMENES:
            malos.append(f"productos[{n}]: regimen tiene que ser uno de {REGIMENES}")
    return malos


def recomendar(cliente, pid: str, producto: dict, mercado: dict, traza: list) -> list[dict]:
    textos = los_mas_informativos(textos_con_id(producto), OPINIONES_QUE_LEE)
    pubs = (mercado.get(producto["busqueda"]) or {}).get("publicaciones", [])[:PUBLICACIONES_QUE_VE]
    oferta = "\n".join(f"- {x['titulo']} | ${x.get('precio') or '?'} | +{x.get('vendidos', 0)} vendidos"
                       f"{' | Compra Internacional' if x.get('internacional') else ''}" for x in pubs if x.get("titulo"))
    prompt = (f"{(AQUI / 'de_una.md').read_text(encoding='utf-8')}\n\n---\n\nPRODUCTO: {producto['titulo']} (búsqueda: {producto['busqueda']}; "
              f"${producto['precio']:,}; +{producto['vendidos']} vendidos)\n\nTEXTOS\n" + "\n".join(f"[{i}] {t[:400]}" for i, t in textos.items())
              + f"\n\nLO QUE HOY SE OFRECE EN LA BÚSQUEDA\n{oferta}")
    d = con_reintento(cliente, prompt, lambda x: {"productos": e} if (e := errores(x)) else {}, traza, f"de_una {pid}")
    return [] if errores(d) else d["productos"]


def correr(cliente, particion: str) -> dict:
    ps, mercado, traza = productos(particion), capturas("captura_ml_*.json"), []
    listas = en_paralelo(lambda pid: recomendar(cliente, pid, ps[pid], mercado, traza), list(ps))
    segmentos = []
    for pid, lista in zip(ps, listas):
        for n, p in enumerate(lista, 1):
            # cada recomendación trae su propio grupo: un segmento por producto, con el mismo formato que el programa
            segmentos.append({"id": f"{pid}.{n}", "comparten": True, "personas_del_grupo": None, "busquedas": [ps[pid]["busqueda"]],
                              "grupo": p["grupo"], "quiere": p["quiere"], "problema": p["problema"],
                              "productos": [{**{k: p[k] for k in ("producto", "categoria", "como", "busqueda_ml", "busqueda_1688",
                                                                   "largo_cm", "ancho_cm", "alto_cm") if k in p},
                                             "id": f"{pid}.{n}.P1", "restriccion": {"regimen": p["regimen"], "organismo": p.get("organismo"), "por_que": None}}]})
    return {"version": "de_una_2", "particion": f"{particion}_de_una", "quien": cliente.modelo, "costo": costos({cliente.modelo: traza}),
            "productos_ancla": len(ps), "segmentos": segmentos}


if __name__ == "__main__":
    particion = sys.argv[1] if len(sys.argv) > 1 else "escala_test"
    salida = correr(clientes()[0], particion)
    destino = RAIZ / f"data/serendipia/emprender_{particion}_de_una.json"
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{destino.name}: {salida['costo']}, {len(salida['segmentos'])} productos de {salida['productos_ancla']} productos ancla")
