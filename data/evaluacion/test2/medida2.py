"""Medida 2 del prerregistro: hipótesis válidas según la validación humana a ciega.

Lee las respuestas de cada juez (validacion_<juez>.txt, «H1=si H2=no …»), las cruza con la clave y
cuenta, por brazo, cuántas hipótesis son válidas: una hipótesis vale si todos los jueces marcaron «si».
Con esas, recalcula la medida principal (valor por peso) contando solo lo validado, y la prueba de
permutación. Si hay dos jueces o más, informa en cuántas coinciden.

    python data/evaluacion/test2/medida2.py
"""
import json
import statistics
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(AQUI))
from repeticiones import ARS_POR_USD, permutacion  # noqa: E402

NOMBRES = {"programa": "Patrón Workflow", "un_solo_prompt": "Patrón One-Shot"}


def respuestas() -> dict:
    jueces = {}
    for f in sorted(AQUI.glob("validacion_*.txt")):
        jueces[f.stem.removeprefix("validacion_")] = dict(x.split("=") for x in f.read_text(encoding="utf-8").split())
    return jueces


def main():
    clave = json.loads((AQUI / "validacion_clave.json").read_text(encoding="utf-8"))
    jueces = respuestas()
    valida = {h: all(j.get(h) == "si" for j in jueces.values()) for h in clave}
    por_id = {(c["corrida"], c["id"]): valida[h] for h, c in clave.items()}

    rep = json.loads((AQUI / "repeticiones.json").read_text(encoding="utf-8"))
    salida = {"jueces": sorted(jueces), "brazos": {}}
    vpp = {}
    for brazo, corridas in rep["corridas"].items():
        conteo = {r: sum(1 for h, c in clave.items() if c["brazo"] == brazo and all(j.get(h) == r for j in jueces.values()))
                  for r in ("si", "no", "nose")}
        total = sum(1 for c in clave.values() if c["brazo"] == brazo)
        vpp[brazo] = []
        for c in corridas:
            archivo = RAIZ / f"data/serendipia/hipotesis_{c['corrida']}.json"
            ranking = json.loads(archivo.read_text(encoding="utf-8"))["ranking"] if archivo.exists() else []
            valor = sum(r["puntaje"] for r in ranking if por_id.get((c["corrida"], r["id"])))
            vpp[brazo].append(valor / (c["costo_usd"] * ARS_POR_USD))
        salida["brazos"][brazo] = {"hipotesis": total, "validas": sum(1 for h, c in clave.items() if c["brazo"] == brazo and valida[h]),
                                   "unanimes": conteo, "valor_por_peso_validado": [round(v, 1) for v in vpp[brazo]],
                                   "media": round(statistics.mean(vpp[brazo]), 1), "mediana": round(statistics.median(vpp[brazo]), 1)}
    salida["p_permutacion_unilateral"] = permutacion(vpp["programa"], vpp["un_solo_prompt"])
    if len(jueces) > 1:
        a, b = list(jueces.values())[:2]
        salida["coinciden"] = sum(a.get(h) == b.get(h) for h in clave)
        salida["casos"] = len(clave)
    (AQUI / "medida2.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    for brazo, d in salida["brazos"].items():
        print(f"{NOMBRES[brazo]}: {d['validas']} de {d['hipotesis']} válidas; valor por peso validado {d['media']} (mediana {d['mediana']})")
    print("p =", salida["p_permutacion_unilateral"], "| jueces:", ", ".join(salida["jueces"]))


if __name__ == "__main__":
    main()
