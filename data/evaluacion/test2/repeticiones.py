"""Test de las repeticiones (PRERREGISTRO.md, «Repeticiones»): valor de las oportunidades ajustado por
riesgo dividido por el costo de descubrirlas, por corrida, y test de permutación unilateral.

    python data/evaluacion/test2/repeticiones.py
"""
import json
import random
import statistics
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ))
from harness.semillas import SEMILLA_MADRE  # noqa: E402

ARS_POR_USD = 1645                 # dólar oficial venta de la corrida 1, fijo para todas (prerregistro)
PERMUTACIONES = 100_000
BRAZOS = {"programa": ("escala_test", range(1, 5)), "un_solo_prompt": ("escala_test_de_una", range(1, 12))}
# Corrida 1: los archivos de emparejar se sobrescribían y la primera captura de 1688 del baseline no guardaba
# su costo; estos montos salen de las trazas de cada corrida y de la API de Apify (costo_apify.json, por corrida).
COSTO_CORRIDA_1 = {"escala_test": {"claude": 0.5499 + 5.863, "apify": 2.7796},
                   "escala_test_de_una": {"claude": 0.0131 + 0.2882, "apify": 0.1064}}


def corrida(nombre: str) -> dict | None:
    s = RAIZ / "data/serendipia"
    archivos = [s / f"emprender_{nombre}.json", s / f"hipotesis_{nombre}.json", s / f"emparejados_{nombre}.json"]
    if archivos[0].exists() and not any(sg.get("productos") for sg in json.loads(archivos[0].read_text(encoding="utf-8"))["segmentos"]):
        usd = json.loads(archivos[0].read_text(encoding="utf-8"))["costo"]["usd"]       # no entregó nada medible: valor 0
        return {"corrida": nombre, "hipotesis": 0, "valor_ars": 0, "costo_usd": usd, "valor_por_peso": 0.0}
    if not all(a.exists() for a in archivos):
        return None
    emp, hip, par = (json.loads(a.read_text(encoding="utf-8")) for a in archivos)
    if nombre in COSTO_CORRIDA_1:
        claude, apify = COSTO_CORRIDA_1[nombre]["claude"], COSTO_CORRIDA_1[nombre]["apify"]
    else:
        claude = par["costo_acumulado_usd"]
        apify = sum(json.loads(f.read_text(encoding="utf-8")).get("costo_usd", 0)
                    for f in (RAIZ / "data/capturas").glob(f"captura_1688_fotos_{nombre}_2*.json"))
    usd = emp["costo"]["usd"] + claude + apify
    valor = sum(r["puntaje"] for r in hip["ranking"])
    return {"corrida": nombre, "hipotesis": len(hip["ranking"]), "valor_ars": valor, "costo_usd": round(usd, 4),
            "valor_por_peso": round(valor / (usd * ARS_POR_USD), 1)}


def permutacion(a: list, b: list) -> float:
    azar, obs, juntos = random.Random(SEMILLA_MADRE), statistics.mean(a) - statistics.mean(b), a + b
    mayores = 0
    for _ in range(PERMUTACIONES):
        azar.shuffle(juntos)
        if statistics.mean(juntos[:len(a)]) - statistics.mean(juntos[len(a):]) >= obs:
            mayores += 1
    return (mayores + 1) / (PERMUTACIONES + 1)


if __name__ == "__main__":
    res = {}
    for brazo, (base, rango) in BRAZOS.items():
        res[brazo] = [c for n in rango if (c := corrida(base if n == 1 else f"{base}_r{n}"))]
    a, b = ([c["valor_por_peso"] for c in res[k]] for k in BRAZOS)
    salida = {"corridas": res, "medias": [statistics.mean(a), statistics.mean(b)], "medianas": [statistics.median(a), statistics.median(b)],
              "p_permutacion_unilateral": permutacion(a, b) if len(a) > 1 and len(b) > 1 else None}
    (Path(__file__).parent / "repeticiones.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in salida.items() if k != "corridas"}, ensure_ascii=False), {k: len(v) for k, v in res.items()})
