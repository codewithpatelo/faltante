"""Búsqueda por imagen en 1688: con la foto de una publicación de Mercado Libre, las ofertas del
mismo producto en 1688 (precio, vendidos, pedido mínimo). Es lo que hace el importador a mano.

1688 exige una cuenta con teléfono chino para buscar por imagen; se usa el actor de Apify
memo23/1688-image-search-scraper, que no necesita cuenta de 1688. Token en APIFY_TOKEN.

Se buscan solo los productos que ya pasaron restricciones, demanda y saturación (harness/converger.py):
es el chequeo más caro y no se gasta en lo descartado. De cada producto, la foto de sus líderes en
Mercado Libre; el resultado queda en data/capturas/captura_1688_imagen_<particion>_<fecha>.json.

    python -m harness.proveedores escala_dev
    python -m harness.proveedores probar <url de imagen> [...]
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from harness.voces import RAIZ

ACTOR = "memo23~1688-image-search-scraper"
IMAGENES_POR_PRODUCTO = 2       # las fotos de los dos líderes: una sola puede ser un combo o una foto de ambiente
OFERTAS_POR_IMAGEN = 10         # las primeras del resultado: 1688 ordena por parecido con la foto
IMAGENES_POR_LLAMADA = 6        # una llamada sincrónica de Apify corta a los 300 s
EN_PARALELO = 4
ESPERA_S = 280


def buscar(imagenes: list[str], detalle: bool = True, por_imagen: int = OFERTAS_POR_IMAGEN) -> list[dict]:
    """Ofertas de 1688 parecidas a cada imagen; cada fila trae sourceImageUrl."""
    cuerpo = json.dumps({"imageUrls": imagenes, "maxResultsPerImage": por_imagen, "scrapeDetails": detalle}).encode()
    pedido = urllib.request.Request(
        f"https://api.apify.com/v2/acts/{ACTOR}/run-sync-get-dataset-items?timeout={ESPERA_S}", data=cuerpo,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {os.environ['APIFY_TOKEN']}"})
    try:
        with urllib.request.urlopen(pedido, timeout=ESPERA_S + 20) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Apify respondió {e.code}: {e.read().decode()[:400]} (APIFY_TOKEN de {len(os.environ['APIFY_TOKEN'])} caracteres)")


def vendidos(texto) -> int:
    """'1100+', '<10', '2.3万+' -> unidades (万 = 10.000)."""
    m = re.search(r"([\d.]+)\s*(万)?", str(texto or ""))
    return int(float(m.group(1)) * (10000 if m.group(2) else 1)) if m else 0


def oferta(f: dict) -> dict:
    """`precio_cny` es el "desde" de la oferta (su variante más barata) y `precio_max_cny` la más cara: el actor
    no dice cuál variante es la de la foto, así que el costo se calcula con el rango."""
    precios = [e.get("unitPrice") for e in f.get("tierPricing") or [] if e.get("unitPrice")] or [f.get("priceValue")]
    return {"id": f.get("offerId"), "titulo": f.get("title"), "precio_cny": f.get("priceValue"), "precio_max_cny": max(precios),
            "pedido_minimo": f.get("moq"), "vendidos": vendidos(f.get("soldCount")), "recompra": f.get("offerRepurchaseRate"),
            "imagen": f.get("image"), "imagen_ml": f.get("sourceImageUrl"), "proveedor": f.get("supplierName"),
            "antiguedad": f.get("supplierYears"), "fabrica": f.get("bizType") == "生产加工", "por_unidad": "一件代发" in json.dumps(f, ensure_ascii=False)}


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
    """Búsqueda de Mercado Libre -> fotos de sus líderes, para los productos a los que solo les falta 1688."""
    from harness import converger as C
    emprendido = json.loads((RAIZ / f"data/serendipia/emprender_{particion}.json").read_text(encoding="utf-8"))
    ml, hecho = C.capturas("captura_ml_*.json"), C.capturas("captura_1688_imagen_*.json")
    faltan = {}
    for g in C.converger(emprendido, ml, {}, None)["grupos"]:
        for p in g["productos"]:
            if p["estado"] == "falta dato" and "1688" in p["motivo"] and p["busqueda_ml"] not in hecho:
                fotos = [C.en_jpg(x["imagen"]) for x in C.lideres(ml[p["busqueda_ml"]]) if (x.get("imagen") or "").startswith("http")]
                if fotos:
                    faltan[p["busqueda_ml"]] = fotos[:IMAGENES_POR_PRODUCTO]
    return faltan


def capturar(particion: str, tope: int | None = None) -> dict:
    faltan = dict(list(pendientes(particion).items())[:tope])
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
                if not f.get("isAd") and f.get("priceValue") and f.get("sourceImageUrl") in de:
                    busquedas[de[f["sourceImageUrl"]]]["ofertas"].append(oferta(f))
    busquedas = {b: c for b, c in busquedas.items() if c["ofertas"]}        # sin ofertas no se guarda: se reintenta
    fecha = datetime.date.today().isoformat()
    salida = {"fecha": fecha, "fuente": f"búsqueda por imagen en 1688 con la foto de los líderes de Mercado Libre (Apify {ACTOR})",
              "cambios": cambios(), "pedidos": len(faltan), "errores": errores, "busquedas": busquedas}
    destino = RAIZ / f"data/capturas/captura_1688_imagen_{particion}_{fecha}.json"
    n = 1
    while destino.exists():                         # los datos crudos se agregan, no se pisan
        n += 1
        destino = destino.with_name(f"captura_1688_imagen_{particion}_{fecha}_{n}.json")
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(busquedas)} de {len(faltan)} productos con ofertas de 1688; {len(errores)} lotes con error -> {destino.name}")
    for e in errores[:3]:
        print("  error:", e)
    return salida


if __name__ == "__main__":
    if sys.argv[1] == "probar":
        for f in buscar(sys.argv[2:], por_imagen=5):
            print(json.dumps(oferta(f), ensure_ascii=False))
    else:
        capturar(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else None)
