"""Búsqueda por imagen en 1688: con la foto de una publicación de Mercado Libre, las ofertas del
mismo producto en 1688 (precio, vendidos, pedido mínimo). Es lo que hace el importador a mano.

1688 exige una cuenta con teléfono chino para buscar por imagen; se usa el actor de Apify
memo23/1688-image-search-scraper, que no necesita cuenta de 1688. Token en APIFY_TOKEN.

    python -m harness.proveedores probar <url de imagen> [...]
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

ACTOR = "memo23~1688-image-search-scraper"
OFERTAS_POR_IMAGEN = 20         # las primeras del resultado: 1688 ordena por parecido con la foto
ESPERA_S = 280                  # tope de una llamada sincrónica de Apify (300 s)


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
        raise SystemExit(f"Apify respondió {e.code}: {e.read().decode()[:400]} (APIFY_TOKEN de {len(os.environ['APIFY_TOKEN'])} caracteres)")


if __name__ == "__main__" and sys.argv[1] == "probar":
    filas = buscar(sys.argv[2:], por_imagen=5)
    print(len(filas), "ofertas")
    for f in filas:
        print(json.dumps({k: v for k, v in f.items() if k not in ("images", "attributes", "variants", "descriptionText")}, ensure_ascii=False)[:1500])
