"""Búsqueda por imagen en 1688: con la foto de una publicación de Mercado Libre, las ofertas del
mismo producto en 1688 (precio, vendidos, pedido mínimo). Es lo que hace el importador a mano.

1688 exige una cuenta con teléfono chino para buscar por imagen; se usa el actor de Apify
laptime/1688-scraper, que no necesita cuenta de 1688. Token en APIFY_TOKEN.

Se buscan solo los productos que ya pasaron restricciones, demanda y saturación (harness/converger.py):
es el chequeo más caro y no se gasta en lo descartado. De cada producto, la foto de sus líderes en
Mercado Libre; el resultado queda en data/capturas/captura_1688_fotos_<particion>_<fecha>.json.

    python -m harness.proveedores escala_dev
    python -m harness.proveedores probar <url de imagen> [...]
    python -m harness.proveedores gastado        # lo que Apify cobró, de su API
"""

from __future__ import annotations

import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from harness.voces import RAIZ

ACTOR = "laptime~1688-scraper"            # busca por foto y abre cada oferta: escalones por cantidad, variantes y peso, sin cuenta de 1688
OFERTAS_POR_IMAGEN = 10         # las primeras del resultado: 1688 ordena por parecido con la foto
IMAGENES_POR_LLAMADA = 40       # fotos por corrida del actor
EN_PARALELO = 3                 # corridas a la vez (el plan gratuito de Apify admite 5)
VARIANTES_QUE_GUARDA = 40       # una oferta puede tener cientos (color por modelo); con 40 alcanza para ubicar la de la foto
ESPERA_S = 2400                 # tope de espera de una corrida


def _apify(ruta: str, cuerpo: dict | None = None):
    pedido = urllib.request.Request(f"https://api.apify.com/v2/{ruta}", data=json.dumps(cuerpo).encode() if cuerpo is not None else None,
                                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {os.environ['APIFY_TOKEN']}"})
    try:
        with urllib.request.urlopen(pedido, timeout=120) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Apify respondió {e.code}: {e.read().decode()[:300]} (APIFY_TOKEN de {len(os.environ['APIFY_TOKEN'])} caracteres)")


COSTOS: list[float] = []         # USD que Apify cobró por cada corrida de esta ejecución (usageTotalUsd)


def gastado() -> dict:
    """Lo que Apify cobró por todas las corridas de la cuenta, de su API: total, por día y cantidad de corridas."""
    corridas = _apify("actor-runs?limit=1000&desc=1")["data"]["items"]
    por_dia: dict[str, float] = {}
    for c in corridas:
        por_dia[c["startedAt"][:10]] = round(por_dia.get(c["startedAt"][:10], 0) + (c.get("usageTotalUsd") or 0), 4)
    return {"fuente": "API de Apify, usageTotalUsd de cada corrida de la cuenta", "corridas": len(corridas),
            "usd": round(sum(por_dia.values()), 4), "usd_por_dia": dict(sorted(por_dia.items())),
            "detalle": sorted([c["startedAt"], round(c.get("usageTotalUsd") or 0, 4)] for c in corridas),
            "limites": _apify("users/me/limits").get("data")}


def buscar(imagenes: list[str], detalle: bool = True, por_imagen: int = OFERTAS_POR_IMAGEN) -> list[dict]:
    """Ofertas de 1688 parecidas a cada imagen; cada fila trae searchImageUrl. Lanza una corrida del actor,
    espera a que termine y baja sus filas (una corrida larga en vez de muchas cortas: el plan gratuito de
    Apify admite pocas corridas a la vez)."""
    corrida = _apify(f"acts/{ACTOR}/runs", {"imageUrls": imagenes, "maxResults": por_imagen, "includeDetails": detalle, "excludeAds": True})["data"]
    limite = time.time() + ESPERA_S
    while corrida["status"] in ("READY", "RUNNING"):
        if time.time() > limite:
            break                                   # se baja lo que haya juntado; lo que falte se reintenta al volver a correr
        time.sleep(15)
        corrida = _apify(f"actor-runs/{corrida['id']}")["data"]
    COSTOS.append(corrida.get("usageTotalUsd") or 0)
    return _apify(f"datasets/{corrida['defaultDatasetId']}/items?clean=true")


def oferta(f: dict) -> dict:
    """Lo que el convergente usa de una oferta. `escalones`: precio por cantidad (el mayorista es el último);
    `variantes`: cada una con su nombre, precio y peso, porque el "desde" de la oferta es la más barata."""
    return {"id": f.get("offerId"), "titulo": f.get("title"), "imagen": f.get("imageUrl"), "imagen_ml": f.get("searchImageUrl"),
            "parecido": f.get("similarityScore"), "precio_cny": f.get("priceMin") or f.get("price"), "precio_max_cny": f.get("priceMax"),
            "pedido_minimo": f.get("minOrderQuantity"), "unidad": f.get("unit"),
            "escalones": [{"desde": e.get("minQuantity"), "precio_cny": e.get("price")} for e in f.get("quantityPrices") or []],
            "variantes": [{"nombre": " / ".join(map(str, v.get("specs") or [])), "precio_cny": v.get("promotionPrice") or v.get("price"),
                           "peso_kg": v.get("weightKg"), "vendidos": v.get("unitsSold")} for v in f.get("skus") or []][:VARIANTES_QUE_GUARDA],
            "peso_kg": f.get("unitWeightKg"), "vendidos": f.get("soldCount") or 0, "recompra": f.get("repurchaseRate"),
            "proveedor": f.get("supplierName"), "antiguedad": f.get("supplierYears"), "tipo": f.get("supplierBusinessType"),
            "superfabrica": f.get("isSuperFactory"), "por_unidad": f.get("supportsDropshipping"), "anuncio": f.get("isAd")}


def cambios() -> dict:
    """Tipos de cambio del día, de API: yuanes por dólar (open.er-api.com) y pesos por dólar oficial,
    punta vendedora, que es al que se paga una importación (dolarapi.com)."""
    def leer(url):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "faltante"}), timeout=30) as r:
            return json.loads(r.read())
    oficial = leer("https://dolarapi.com/v1/dolares/oficial")
    return {"cny_por_usd": leer("https://open.er-api.com/v6/latest/USD")["rates"]["CNY"], "ars_por_usd": oficial["venta"],
            "fuente": "open.er-api.com (CNY) y dolarapi.com, dólar oficial venta (ARS)", "actualizado": oficial.get("fechaActualizacion")}


def pendientes(particion: str) -> dict[str, list[str]]:
    """Búsqueda de Mercado Libre -> fotos de sus líderes sin buscar, para los productos a los que solo les falta 1688."""
    from harness import converger as C
    emprendido = json.loads((RAIZ / f"data/serendipia/emprender_{particion}.json").read_text(encoding="utf-8"))
    ml, hecho = C.capturas("captura_ml_*.json"), C.capturas_1688()
    compiten = C.guardado(f"data/serendipia/emparejados_{particion}.json", "competidores") or None
    productos = {p["id"]: p for s in emprendido["segmentos"] for p in s.get("productos") or []}
    faltan = {}
    for g in C.converger(emprendido, ml, hecho, {"cny_por_usd": 1.0, "ars_por_usd": 1.0}, {}, None, compiten)["grupos"]:
        for fila in g["productos"]:
            if fila["estado"] == "falta dato" and fila["motivo"] == "falta buscarlo por imagen en 1688":
                p = productos[fila["id"]]
                de = compiten.get(p["id"]) if compiten else None
                fotos = C.fotos_de(C.sin_marca(C.lideres(ml[p["busqueda_ml"]], de), de))
                nuevas = [f for f in fotos if f not in (hecho.get(p["busqueda_ml"]) or {}).get("imagenes", [])]
                if nuevas:
                    faltan[p["busqueda_ml"]] = list(dict.fromkeys(faltan.get(p["busqueda_ml"], []) + nuevas))
    return faltan


def capturar(particion: str, tope: int | None = None) -> dict:
    faltan = dict(list(pendientes(particion).items())[:tope])
    if not faltan:                                  # nada que buscar: no se guarda una captura vacía
        print("nada pendiente para buscar en 1688")
        return {}
    de = {foto: b for b, fotos in faltan.items() for foto in fotos}
    fotos = list(de)
    lotes = [fotos[i:i + IMAGENES_POR_LLAMADA] for i in range(0, len(fotos), IMAGENES_POR_LLAMADA)]
    busquedas = {b: {"fuente": "imagen", "imagenes": f, "ofertas": []} for b, f in faltan.items()}
    errores = []

    def uno(lote):
        try:
            return buscar(lote)
        except Exception as e:                      # un lote caído no tira la captura: queda anotado y se reintenta al volver a correr
            errores.append(str(e)[:300])
            return []
    with ThreadPoolExecutor(EN_PARALELO) as pool:
        for filas in pool.map(uno, lotes):
            for f in filas:
                if (f.get("priceMin") or f.get("price")) and f.get("searchImageUrl") in de:
                    busquedas[de[f["searchImageUrl"]]]["ofertas"].append(oferta(f))
    busquedas = {b: c for b, c in busquedas.items() if c["ofertas"]}        # sin ofertas no se guarda: se reintenta
    fecha = datetime.date.today().isoformat()
    salida = {"fecha": fecha, "fuente": f"búsqueda por imagen en 1688 con la foto de los líderes de Mercado Libre (Apify {ACTOR})",
              "cambios": cambios(), "costo_usd": round(sum(COSTOS), 4), "pedidos": len(faltan), "errores": errores, "busquedas": busquedas}
    destino = RAIZ / f"data/capturas/captura_1688_fotos_{particion}_{fecha}.json"
    n = 1
    while destino.exists():                         # los datos crudos se agregan, no se pisan
        n += 1
        destino = destino.with_name(f"captura_1688_fotos_{particion}_{fecha}_{n}.json")
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(busquedas)} de {len(faltan)} productos con ofertas de 1688; {len(errores)} lotes con error -> {destino.name}")
    for e in errores[:3]:
        print("  error:", e)
    return salida


if __name__ == "__main__":
    if sys.argv[1] == "gastado":
        g = gastado()
        (RAIZ / "data/evaluacion/costo_apify.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(g, ensure_ascii=False))
    elif sys.argv[1] == "probar":
        filas = buscar(sys.argv[2:], por_imagen=5)
        print(len(filas), "ofertas; campos con dato en la primera:", sorted(k for k, v in (filas[0] if filas else {}).items() if v not in (None, [], "")))
        for f in filas:
            print(json.dumps(oferta(f), ensure_ascii=False))
    else:
        capturar(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else None)
