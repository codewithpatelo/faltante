"""Arma la validación humana final (medida 2 del prerregistro): las hipótesis de los dos brazos de test,
mezcladas y sin decir de cuál es cada una. Por cada hipótesis, lo propuesto, la publicación de Mercado
Libre con la que se la comparó y hasta 3 ofertas de 1688 de las que salió el precio, con sus fotos.

Escribe validacion.json (lo que ve quien juzga, con las fotos adentro) y validacion_clave.json (de qué
brazo es cada una). Corre donde haya internet para bajar las fotos (workflow llm, tarea validacion).

    python data/evaluacion/test2/validacion.py
"""
import json
import random
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ))
from harness import converger as C  # noqa: E402
from harness.emparejar import imagen  # noqa: E402

SEMILLA = 212
OFERTAS_QUE_MUESTRA = 3
BRAZOS = {"programa": ["escala_test"] + [f"escala_test_r{n}" for n in range(2, 5)],            # todas las corridas de test
          "un_solo_prompt": ["escala_test_de_una"] + [f"escala_test_de_una_r{n}" for n in range(2, 12)]}


def main():
    ml = C.capturas("captura_ml_*.json")
    por_foto = {x["imagen"]: x for c in ml.values() for x in c.get("publicaciones") or [] if x.get("imagen")}
    ofertas = {str(o["id"]): o for c in C.capturas_1688().values() for o in c["ofertas"]}
    casos = []
    for brazo, particion in [(b, x) for b, xs in BRAZOS.items() for x in xs]:
        if not (RAIZ / f"data/serendipia/hipotesis_{particion}.json").exists():
            continue
        h = json.loads((RAIZ / f"data/serendipia/hipotesis_{particion}.json").read_text(encoding="utf-8"))
        e = json.loads((RAIZ / f"data/serendipia/emprender_{particion}.json").read_text(encoding="utf-8"))
        como = {p["id"]: p.get("como") for s in e["segmentos"] for p in s.get("productos") or []}
        for g in h["grupos"]:
            for p in g["productos"]:
                if p["estado"] != "hipótesis":
                    continue
                usadas = p["evidencia"]["proveedor_1688"]["ofertas"][:OFERTAS_QUE_MUESTRA]
                fotos_ml = list(dict.fromkeys(o["foto"] for o in usadas))
                casos.append({"brazo": brazo, "corrida": particion, "id": p["id"], "para": g["enunciado"], "producto": p["producto"], "como": como.get(p["id"]),
                              "ml": [{"titulo": (por_foto.get(f) or {}).get("titulo"), "precio": (por_foto.get(f) or {}).get("precio"),
                                      "foto": (imagen(f) or {}).get("source")} for f in fotos_ml],
                              "o1688": [{"id": o["id"], "titulo": o["titulo"], "precio_cny": o["lote"],
                                         "foto": (imagen(ofertas[str(o["id"])]["imagen"]) or {}).get("source") if str(o["id"]) in ofertas else None}
                                        for o in usadas]})
    random.Random(SEMILLA).shuffle(casos)
    aqui = Path(__file__).parent
    (aqui / "validacion_clave.json").write_text(json.dumps({f"H{n + 1}": {"brazo": c["brazo"], "corrida": c["corrida"], "id": c["id"]} for n, c in enumerate(casos)},
                                                           ensure_ascii=False, indent=1), encoding="utf-8")
    (aqui / "validacion.json").write_text(json.dumps([{"n": f"H{n + 1}", **{k: v for k, v in c.items() if k not in ("brazo", "corrida", "id")}}
                                                      for n, c in enumerate(casos)], ensure_ascii=False), encoding="utf-8")
    print(len(casos), "hipótesis para validar")


if __name__ == "__main__":
    main()
