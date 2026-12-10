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


DESDE = "2026-12-02T20:00"         # las corridas de Apify de las repeticiones empiezan después de esta hora (UTC)
HASTA = "2026-12-03"               # y terminan antes de esta (después vienen las del agente ReAct, test3)


def apify_por_captura(patron: str = "captura_1688_fotos_escala_test*_r*_2*.json", desde: str = DESDE, hasta: str | None = HASTA,
                      excluir: str | None = "_react") -> dict:
    """Costo de Apify de cada captura de las repeticiones. Algunas guardaron 0 porque Apify termina de
    contabilizar después de que la corrida devuelve; lo que la API registra en la ventana y no quedó
    atribuido se reparte entre esas capturas por cantidad de fotos, así la suma coincide con la API."""
    caps = {f: json.loads(f.read_text(encoding="utf-8")) for f in (RAIZ / "data/capturas").glob(patron) if not (excluir and excluir in f.name)}
    fotos = {f: sum(len(b["imagenes"]) for b in c["busquedas"].values()) for f, c in caps.items()}
    api = sum(u for s, u in json.loads((RAIZ / "data/evaluacion/costo_apify.json").read_text(encoding="utf-8"))["detalle"]
              if s >= desde and (hasta is None or s < hasta))
    sin = [f for f, c in caps.items() if not c.get("costo_usd")]
    resto = api - sum(c.get("costo_usd") or 0 for c in caps.values())
    por_foto = resto / sum(fotos[f] for f in sin) if sin else 0
    return {f.name: (c.get("costo_usd") or fotos[f] * por_foto) for f, c in caps.items()}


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
        apify = sum(u for f, u in APIFY.items() if f.startswith(f"captura_1688_fotos_{nombre}_2"))
    usd = emp["costo"]["usd"] + claude + apify
    valor = sum(r["puntaje"] for r in hip["ranking"])
    return {"corrida": nombre, "hipotesis": len(hip["ranking"]), "valor_ars": valor, "costo_usd": round(usd, 4),
            "valor_por_peso": round(valor / (usd * ARS_POR_USD), 1)}


def permutacion(a: list, b: list, bilateral: bool = False) -> float:
    """Unilateral (a mayor que b) o bilateral (la diferencia, en cualquier sentido, al menos tan grande)."""
    azar, obs, juntos = random.Random(SEMILLA_MADRE), statistics.mean(a) - statistics.mean(b), a + b
    mayores = 0
    for _ in range(PERMUTACIONES):
        azar.shuffle(juntos)
        d = statistics.mean(juntos[:len(a)]) - statistics.mean(juntos[len(a):])
        if (abs(d) >= abs(obs) - 1e-9) if bilateral else (d >= obs):
            mayores += 1
    return (mayores + 1) / (PERMUTACIONES + 1)


if __name__ == "__main__":
    APIFY = apify_por_captura()
    res = {}
    for brazo, (base, rango) in BRAZOS.items():
        res[brazo] = [c for n in rango if (c := corrida(base if n == 1 else f"{base}_r{n}"))]
    a, b = ([c["valor_por_peso"] for c in res[k]] for k in BRAZOS)
    salida = {"corridas": res, "medias": [statistics.mean(a), statistics.mean(b)], "medianas": [statistics.median(a), statistics.median(b)],
              "p_permutacion_unilateral": permutacion(a, b) if len(a) > 1 and len(b) > 1 else None}
    (Path(__file__).parent / "repeticiones.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in salida.items() if k != "corridas"}, ensure_ascii=False), {k: len(v) for k, v in res.items()})
