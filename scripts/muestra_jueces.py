"""Arma la muestra para que una persona juzgue a ciegas lo mismo que los dos jueces de harness/emparejar.py.

A) ¿La oferta de 1688 es el mismo producto que la publicación de Mercado Libre? (juez con visión)
B) ¿La publicación de Mercado Libre compite con el producto propuesto? (juez de competidores)

No es al azar sobre lo que decidió el juez: la mitad de los casos son los que el juez aceptó y la mitad
los que rechazó, mezclados, para que las dos respuestas posibles estén y la regla tonta ("siempre sí")
acierte la mitad. Baja las fotos en miniatura para que la página las pueda mostrar sin salir a internet.

    python scripts/muestra_jueces.py escala_dev
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from harness import converger as C  # noqa: E402
from harness.emparejar import imagen  # noqa: E402
from harness.voces import RAIZ  # noqa: E402

SEMILLA = 212
PARES_POR_VEREDICTO = {"mismo": 8, "variante": 4, "otro": 4}
COMPETIDORES_POR_RESPUESTA = 6


def muestra(particion: str) -> dict:
    azar = random.Random(SEMILLA)
    emp = json.loads((RAIZ / f"data/serendipia/emparejados_{particion}.json").read_text(encoding="utf-8"))
    emprendido = json.loads((RAIZ / f"data/serendipia/emprender_{particion}.json").read_text(encoding="utf-8"))
    ml, c1688 = C.capturas("captura_ml_*.json"), C.capturas_1688()
    ofertas = {(o["imagen_ml"], str(o["id"])): o for c in c1688.values() for o in c["ofertas"]}
    por_veredicto = {v: [] for v in PARES_POR_VEREDICTO}
    for foto, j in emp["fotos"].items():
        for oid, o in j["ofertas"].items():
            if (foto, oid) in ofertas:
                por_veredicto[o["veredicto"]].append((foto, oid))
    pares = []
    for v, n in PARES_POR_VEREDICTO.items():
        fotos_usadas = set()
        for foto, oid in azar.sample(por_veredicto[v], len(por_veredicto[v])):
            if len([p for p in pares if p["juez"] == v]) == n:
                break
            if foto in fotos_usadas:             # una publicación de Mercado Libre aparece una sola vez por veredicto
                continue
            o, j = ofertas[(foto, oid)], emp["fotos"][foto]
            a, b = imagen(foto), imagen(o["imagen"])
            if a and b:
                fotos_usadas.add(foto)
                pares.append({"juez": v, "ml": {"titulo": j["titulo_ml"], "precio": j["precio_ml"], "foto": a["source"]},
                              "o1688": {"id": oid, "titulo": o["titulo"], "foto": b["source"],
                                        "variantes": [x["nombre"] for x in o.get("variantes") or []][:8]}})
    azar.shuffle(pares)
    productos = [p for s in emprendido["segmentos"] for p in s.get("productos") or [] if p["id"] in emp["competidores"]]
    si, no = [], []
    for p in azar.sample(productos, len(productos)):
        pubs = sorted(C.locales(ml.get(p["busqueda_ml"])), key=lambda x: -x["vendidos"])[:30]
        dentro = [x for x in pubs if x["titulo"] in emp["competidores"][p["id"]]]
        fuera = [x for x in pubs if x["titulo"] not in emp["competidores"][p["id"]]]
        for lista, destino in ((dentro, si), (fuera, no)):
            if lista and len(destino) < COMPETIDORES_POR_RESPUESTA:
                x = azar.choice(lista)
                destino.append({"juez": destino is si, "producto": p["producto"], "como": p["como"], "id": p["id"],
                                "publicacion": {"titulo": x["titulo"], "precio": x["precio"]}})
                break
        if len(si) == len(no) == COMPETIDORES_POR_RESPUESTA:
            break
    competencia = si + no
    azar.shuffle(competencia)
    return {"semilla": SEMILLA, "particion": particion, "juez_de_fotos": emp["juez"], "juez_de_competidores": emp.get("juez_de_competidores"),
            "pares": [{"n": n + 1, **p} for n, p in enumerate(pares)],
            "competencia": [{"n": n + 1, **c} for n, c in enumerate(competencia)]}


if __name__ == "__main__":
    particion = sys.argv[1] if len(sys.argv) > 1 else "escala_dev"
    m = muestra(particion)
    (RAIZ / "data/evaluacion/emparejar").mkdir(parents=True, exist_ok=True)
    (RAIZ / "data/evaluacion/emparejar/muestra.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
    print(f"{len(m['pares'])} pares de fotos y {len(m['competencia'])} casos de competencia")
