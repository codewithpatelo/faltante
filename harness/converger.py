"""La parte convergente: lo que chequea un importador antes de traer algo, con datos y sin jueces.

Por cada grupo identificable con sus productos (harness/emprender.py), del supuesto que más
barato tira la idea al más caro de verificar:

    1 restricciones   ¿se puede traer? Prohibido descarta; con trámite sigue y queda anotado.
    2 demanda         ¿se paga por resolver este problema? Votos con los pies: lo que vendieron los
                      líderes de TODOS los productos que lo resuelven (la demanda es del problema,
                      no de un producto).
    3 saturación      ¿hay lugar? Las ventas de los líderes no están concentradas en uno o dos.
    4 rentabilidad    precio en Mercado Libre contra costo puesto con el precio de 1688 (flete,
                      arancel, tasa de estadística, comisión, impuestos, publicidad y devoluciones).
    5 pedido mínimo   lo que pide el proveedor de 1688 contra lo que vende un competidor típico.

Los criterios 2, 3 y 4 son los del checklist de investigación de producto de Jungle Scout
(demanda de los 10 líderes, ventas repartidas, margen) adaptados a lo que Mercado Libre muestra;
1 y 5 son práctica de importadores (iProfesional, 16/7/2026). Lo que pasa todo sale como
hipótesis: «conviene importar X de 1688 y venderlo a $ en Mercado Libre al grupo ...».
Mercado Libre se captura desde el navegador (scripts/captura_ml.js); 1688, por imagen con la foto de
los líderes (harness/proveedores.py) o, si falta, por palabra (scripts/captura_1688.js). Sin LLM.

    python -m harness.converger escala_dev
"""

from __future__ import annotations

import json
import statistics
import sys

from harness import umbrales as U
from harness.chequeos import margen
from harness.emprender import enunciado
from harness.voces import RAIZ

LIDERES = 10                    # Jungle Scout mira los 10 primeros de la búsqueda
DEMANDA_MINIMA = 3000           # unidades vendidas entre los líderes (Jungle Scout: 3.000 por mes entre los 10 primeros).
                                # Mercado Libre muestra el acumulado de cada publicación, no el mes: es un piso más laxo, y se declara
HHI_CONCENTRADO = 2500          # índice de Herfindahl-Hirschman de las ventas de los líderes: arriba de 2.500 el mercado está
                                # altamente concentrado (guías de fusiones DOJ/FTC 2010; las de 2023 bajan a 1.800). Es el
                                # "ventas repartidas, no dominadas por uno o dos" de Jungle Scout, con un umbral establecido
ARANCEL = (0.20, 0.35)          # derecho de importación base y alto: arancel externo común del Mercosur para bienes de consumo
                                # final (20%) y el máximo de textiles, calzado y juguetes (35%). SUPUESTO: se confirma por
                                # posición arancelaria al cotizar
OFERTAS_DE_1688 = 10            # las más vendidas de la búsqueda en 1688: el precio es su mediana (cuartiles como rango)


def capturas(patron: str) -> dict:
    juntas = {}
    for f in sorted((RAIZ / "data/capturas").glob(patron)):
        juntas.update(json.loads(f.read_text(encoding="utf-8"))["busquedas"])
    return juntas


def cambios() -> dict | None:
    """Los tipos de cambio (yuanes y pesos por dólar) de la captura de 1688 más reciente: salen de API ese día."""
    todos = [json.loads(f.read_text(encoding="utf-8")).get("cambios") for f in sorted((RAIZ / "data/capturas").glob("captura_1688_*.json"))]
    return next((c for c in reversed(todos) if c), None)


def en_jpg(imagen: str) -> str:
    """La miniatura .webp del listado no la lee 1688; la misma foto en .jpg sí (probado el 2/12)."""
    return imagen.replace("/D_Q_NP_", "/D_NQ_NP_").replace("-E.webp", "-F.jpg").replace(".webp", ".jpg")


def lideres(captura: dict | None) -> list[dict]:
    """Las publicaciones con stock local, no patrocinadas y con precio que más vendieron."""
    pubs = [p for p in (captura or {}).get("publicaciones", []) if p.get("precio") and p.get("url") and not p.get("internacional")]
    return sorted(pubs, key=lambda p: -p["vendidos"])[:LIDERES]


def hhi(ventas: list[int]) -> float | None:
    total = sum(ventas)
    return round(sum((v / total * 100) ** 2 for v in ventas)) if total else None


def proveedor(captura: dict | None, cny_por_usd: float | None) -> dict | None:
    """Precio (cuartiles) y pedido mínimo de las ofertas más vendidas de 1688 para esa búsqueda."""
    ofertas = [o for o in (captura or {}).get("ofertas", []) if o.get("precio_cny")]
    if not ofertas or not cny_por_usd:
        return None
    top = sorted(ofertas, key=lambda o: -(o.get("vendidos") or 0))[:OFERTAS_DE_1688]
    precios = sorted(o["precio_cny"] for o in top)
    q = statistics.quantiles(precios, n=4) if len(precios) >= 2 else [precios[0]] * 3
    minimos = [o["pedido_minimo"] for o in top if o.get("pedido_minimo")]
    return {"fuente": (captura or {}).get("fuente", "palabra"), "ofertas": len(top), "cny": [round(x, 2) for x in q],
            "fob_usd": [round(x / cny_por_usd, 2) for x in q],
            "pedido_minimo": int(statistics.median(minimos)) if minimos else None,
            "ejemplo": {k: top[0].get(k) for k in ("id", "titulo", "precio_cny", "pedido_minimo", "vendidos")}}


def converger_producto(p: dict, ml: dict, c1688: dict, cambio: dict | None) -> dict:
    """Chequeos 1, 3, 4 y 5 de un producto. Devuelve estado, en qué se detuvo y la evidencia."""
    ev = {}
    r = p.get("restriccion") or {}
    ev["restriccion"] = r
    if r.get("regimen") == "prohibido":
        return {"estado": "descartado", "en": "1 restricciones", "motivo": f"prohibido: {r.get('por_que')}", "evidencia": ev}
    captura = ml.get(p["busqueda_ml"])
    if captura is None or captura.get("error"):          # no capturada, o la captura falló: no es "nadie lo vende"
        return {"estado": "falta dato", "en": "3 saturación", "motivo": "falta capturar su búsqueda en Mercado Libre", "evidencia": ev}
    lid = lideres(captura)
    ventas = [x["vendidos"] for x in lid]
    ev["mercado_libre"] = {"lideres": len(lid), "vendidos_de_los_lideres": sum(ventas), "hhi": hhi(ventas),
                           "precio_mediano": int(statistics.median(x["precio"] for x in lid)) if lid else None,
                           "vendidos_del_lider_tipico": int(statistics.median(ventas)) if ventas else 0}
    if ev["mercado_libre"]["hhi"] and ev["mercado_libre"]["hhi"] > HHI_CONCENTRADO and len(lid) >= 2:
        top2 = round(sum(ventas[:2]) / sum(ventas) * 100)
        return {"estado": "descartado", "en": "3 saturación", "evidencia": ev,
                "motivo": f"ventas concentradas: HHI {ev['mercado_libre']['hhi']} (> {HHI_CONCENTRADO}); los 2 primeros tienen el {top2}%"}
    if not lid:
        return {"estado": "falta dato", "en": "4 rentabilidad", "evidencia": ev,
                "motivo": "nadie lo vende con stock local: no hay precio de referencia; el experimento es una preventa"}
    prov = proveedor(c1688.get(p["busqueda_ml"]) or c1688.get(p["busqueda_1688"]), (cambio or {}).get("cny_por_usd"))   # por imagen (harness/proveedores.py) o por palabra
    if prov is None:
        return {"estado": "falta dato", "en": "4 rentabilidad", "motivo": "falta capturar su búsqueda en 1688", "evidencia": ev}
    ev["proveedor_1688"] = prov
    volumen = p["largo_cm"] * p["ancho_cm"] * p["alto_cm"] / 1e6
    m = margen({"fob": prov["fob_usd"], "die": list(ARANCEL), "volumen_m3": max(volumen, 1e-4)}, ev["mercado_libre"]["precio_mediano"], cambio["ars_por_usd"])
    ev["margen"] = m
    base, piso = m["escenarios"]["base"]["margen_neto_pct"], round(U.MIN_MARGEN_NETO * 100, 1)
    if base < piso:
        return {"estado": "descartado", "en": "4 rentabilidad", "evidencia": ev,
                "motivo": f"margen neto base {base}% a ${m['precio_ars']:,} (referencia del sector: {piso}%); "
                          f"costo puesto ${m['escenarios']['base']['costo_puesto_ars']:,}"}
    minimo, tipico = prov["pedido_minimo"], ev["mercado_libre"]["vendidos_del_lider_tipico"]
    if minimo is None:
        return {"estado": "falta dato", "en": "5 pedido mínimo", "evidencia": ev,
                "motivo": "las ofertas de 1688 capturadas no muestran pedido mínimo: falta abrir la oferta"}
    if minimo > tipico:
        return {"estado": "descartado", "en": "5 pedido mínimo", "evidencia": ev,
                "motivo": f"el proveedor pide {minimo} unidades y el líder típico vendió {tipico}"}
    return {"estado": "hipótesis", "en": None, "evidencia": ev,
            "motivo": f"margen neto base {base}%; pedido mínimo {minimo} contra {tipico} vendidas por el líder típico"}


def hipotesis(s: dict, p: dict, r: dict) -> str:
    ev = r["evidencia"]
    tramite = (f" Antes: trámite ante {ev['restriccion'].get('organismo')}." if ev["restriccion"].get("regimen") == "tramite" else "")
    o = ev["proveedor_1688"]
    return (f"Conviene importar «{p['producto']}» de 1688 (≈ ¥{o['cny'][1]} la unidad, pedido mínimo {o['pedido_minimo']}; "
            f"p. ej. oferta {o['ejemplo']['id']}) y venderlo a ≈ ${ev['mercado_libre']['precio_mediano']:,} en Mercado Libre a "
            f"{enunciado(s)}. Margen neto base {ev['margen']['escenarios']['base']['margen_neto_pct']}%.{tramite}")


def converger(emprendido: dict, ml: dict, c1688: dict, cambio: dict | None) -> dict:
    salida = []
    for s in emprendido["segmentos"]:
        if not s.get("comparten") or not s.get("productos"):
            continue
        prods = [p for p in s["productos"] if (p.get("restriccion") or {}).get("regimen") != "prohibido"]
        sin_captura = [p["busqueda_ml"] for p in prods if p["busqueda_ml"] not in ml or ml[p["busqueda_ml"]].get("error")]
        demanda = sum(x["vendidos"] for p in prods for x in lideres(ml.get(p["busqueda_ml"])))
        grupo = {"id": s["id"], "enunciado": enunciado(s), "personas_del_grupo": s["personas_del_grupo"],
                 "demanda_del_problema": demanda, "productos": []}
        if sin_captura:
            grupo["estado"] = "falta dato: capturar en Mercado Libre " + ", ".join(sin_captura)
        elif demanda < DEMANDA_MINIMA:
            grupo["estado"] = f"descartado en 2 demanda: los líderes de sus productos vendieron {demanda} (< {DEMANDA_MINIMA})"
        else:
            grupo["estado"] = f"sigue: los líderes de sus productos vendieron {demanda}"
        for p in s["productos"]:
            r = converger_producto(p, ml, c1688, cambio)
            if r["estado"] != "descartado" and grupo["estado"].startswith("descartado"):
                r = {**r, "estado": "descartado", "en": "2 demanda", "motivo": grupo["estado"]}
            fila = {"id": p["id"], "producto": p["producto"], "busqueda_ml": p["busqueda_ml"], "busqueda_1688": p["busqueda_1688"], **r}
            if r["estado"] == "hipótesis":
                fila["hipotesis"] = hipotesis(s, p, r)
            grupo["productos"].append(fila)
        salida.append(grupo)
    return {"particion": emprendido["particion"], "cambios": cambio, "grupos": salida}


def resumen(c: dict) -> str:
    filas = [p for g in c["grupos"] for p in g["productos"]]
    por = {}
    for p in filas:
        clave = p["estado"] + (f" en {p['en']}" if p["en"] else "")
        por[clave] = por.get(clave, 0) + 1
    return f"{len(c['grupos'])} grupos, {len(filas)} productos: " + "; ".join(f"{k}: {v}" for k, v in sorted(por.items()))


if __name__ == "__main__":
    particion = sys.argv[1] if len(sys.argv) > 1 else "escala_dev"
    emprendido = json.loads((RAIZ / f"data/serendipia/emprender_{particion}.json").read_text(encoding="utf-8"))
    c = converger(emprendido, capturas("captura_ml_*.json"), capturas("captura_1688_*.json"), cambios())
    (RAIZ / f"data/serendipia/hipotesis_{particion}.json").write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
    print(resumen(c))
    for g in c["grupos"]:
        for p in g["productos"]:
            if p["estado"] == "hipótesis":
                print("-", p["hipotesis"])
