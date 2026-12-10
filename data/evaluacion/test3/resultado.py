"""Resultado de las corridas de test del agente ReAct (PRERREGISTRO.md de esta carpeta, escrito antes de correrlas).

Valor por peso de cada corrida del ReAct, con la misma medida y el mismo costo que test2
(data/evaluacion/test2/repeticiones.py), contra las corridas ya hechas del Workflow y del One-Shot
(repeticiones.json). Dos pruebas de permutación bilaterales, corregidas por Holm.

    python data/evaluacion/test3/resultado.py
"""
import json
import statistics
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "test2"))
import repeticiones as R  # noqa: E402

CORRIDAS = range(1, 9)             # 8 corridas (prerregistro)
ALFA = 0.05
DESDE = "2026-12-10T17:50"         # se lanzan después de esta hora (UTC); lo de Apify antes es de otras corridas
COMPARACIONES = {"workflow": "programa", "one_shot": "un_solo_prompt"}   # la primera es la principal


def holm(ps: dict, alfa: float = ALFA) -> dict:
    """Holm: de menor a mayor p, se rechaza mientras p ≤ α/(m − i); la primera que no, corta."""
    rechaza, sigue = {}, True
    for i, (k, p) in enumerate(sorted(ps.items(), key=lambda x: x[1])):
        sigue = sigue and p <= alfa / (len(ps) - i)
        rechaza[k] = sigue
    return rechaza


def comparar(react: list, otros: dict) -> dict:
    ps = {k: R.permutacion(react, v, bilateral=True) for k, v in otros.items()}
    rechaza = holm(ps)
    return {k: {"diferencia_de_medias": round(statistics.mean(react) - statistics.mean(otros[k]), 1), "p_bilateral": ps[k],
                "distinto_con_holm": rechaza[k]} for k in otros}


def main():
    R.APIFY = R.apify_por_captura("captura_1688_fotos_escala_test_react*_2*.json", DESDE, None, None)
    corridas = [R.corrida("escala_test_react" if n == 1 else f"escala_test_react_r{n}") for n in CORRIDAS]
    faltan = [n for n, c in zip(CORRIDAS, corridas) if c is None]
    if faltan:
        sys.exit(f"faltan medir las corridas {faltan}: su emprender, hipotesis y emparejados")
    previas = json.loads((AQUI.parent / "test2/repeticiones.json").read_text(encoding="utf-8"))["corridas"]
    otros = {k: [c["valor_por_peso"] for c in previas[b]] for k, b in COMPARACIONES.items()}
    react = [c["valor_por_peso"] for c in corridas]
    salida = {"corridas": corridas, "media": round(statistics.mean(react), 1), "mediana": statistics.median(react),
              "medias_de_los_otros": {k: round(statistics.mean(v), 1) for k, v in otros.items()},
              "medianas_de_los_otros": {k: statistics.median(v) for k, v in otros.items()},
              "pruebas": comparar(react, otros)}
    (AQUI / "resultado.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in salida.items() if k != "corridas"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
