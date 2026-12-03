"""Cuánto subestima el Patrón One-Shot el costo puesto en Argentina: compara el costo que estimó en su
respuesta con el que calculó el embudo con datos de 1688, producto por producto, en las 11 corridas.

    python data/evaluacion/test2/costo_estimado.py
"""
import json
import statistics
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]


def razones() -> list[float]:
    salida = []
    for sufijo in [""] + [f"_r{n}" for n in range(2, 12)]:
        respuesta = RAIZ / f"data/evaluacion/test2/de_una_respuesta_escala_test{sufijo}.json"
        embudo = RAIZ / f"data/serendipia/hipotesis_escala_test_de_una{sufijo}.json"
        if not embudo.exists():                                  # la corrida no entregó nada medible
            continue
        estimado = {h["producto"]: h.get("costo_puesto_ars")
                    for h in json.loads(json.loads(respuesta.read_text(encoding="utf-8"))["respuesta"])["hipotesis"]}
        for g in json.loads(embudo.read_text(encoding="utf-8"))["grupos"]:
            for p in g["productos"]:
                real = ((p.get("evidencia") or {}).get("oportunidad") or {}).get("costo_puesto_ars")
                if real and estimado.get(p["producto"]):
                    salida.append(real / estimado[p["producto"]])
    return salida


if __name__ == "__main__":
    r = razones()
    print(f"{len(r)} productos con costo verificado; subestimado en {sum(x > 1 for x in r)}; "
          f"costo real / estimado: mediana {statistics.median(r):.2f}, de {min(r):.2f} a {max(r):.2f}")
