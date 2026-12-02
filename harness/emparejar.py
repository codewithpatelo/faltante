"""¿La oferta de 1688 es el mismo producto que la publicación de Mercado Libre?

La búsqueda por imagen (harness/proveedores.py) trae lo parecido a la foto: el producto, sus
repuestos, versiones más simples. Acá un modelo con visión, de otro proveedor que el que propuso los
productos, mira la foto de Mercado Libre y la de cada oferta (skills/mismo_producto) y dice si es
el mismo, una variante u otra cosa. El convergente solo usa el precio de las que son el mismo.

Guarda en data/serendipia/emparejados_<particion>.json y reusa lo ya juzgado.

    ANTHROPIC_API_KEY=... python -m harness.emparejar escala_dev
"""

from __future__ import annotations

import base64
import json
import sys
import urllib.request

from harness import converger as C
from harness.modelo import Claude, con_reintento, costo, en_paralelo
from harness.voces import RAIZ

SKILL = RAIZ / "skills/mismo_producto/SKILL.md"
MODELO = "claude-sonnet-5-5"        # con visión y de otro proveedor que quien propone (DeepSeek)
VERSION = "mismo_producto_3"        # si cambia, se rehace lo guardado
VERSION_COMPETIDORES = "competidores_con_marca_1"
VEREDICTOS = ("mismo", "variante", "otro")
LADO_PX = 300                       # miniaturas: alcanzan para reconocer el producto y cuestan ~120 tokens cada una


def miniatura(url: str) -> str:
    """La misma foto en chico: 1688 (alicdn) acepta el sufijo de tamaño; Mercado Libre, la versión sin 2X."""
    if "alicdn.com" in url:
        return f"{url}_{LADO_PX}x{LADO_PX}.jpg"
    return url.replace("/D_NQ_NP_2X_", "/D_NQ_NP_")


def imagen(url: str) -> dict | None:
    try:
        pedido = urllib.request.Request(miniatura(url), headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(pedido, timeout=30) as r:
            tipo, datos = r.headers.get_content_type(), r.read()
    except Exception:
        return None
    if tipo not in ("image/jpeg", "image/png", "image/webp", "image/gif"):
        return None
    return {"type": "image", "source": {"type": "base64", "media_type": tipo, "data": base64.b64encode(datos).decode()}}


def errores(d: dict, variantes: list[int]) -> list[str]:
    n = len(variantes)
    ofertas = d.get("ofertas") or []
    if sorted(o.get("i") for o in ofertas) != list(range(n)):
        return [f"`ofertas` tiene que traer exactamente una entrada por oferta, i de 0 a {n - 1}"]
    return [f"oferta {o['i']}: veredicto tiene que ser uno de {VEREDICTOS}" for o in ofertas if o.get("veredicto") not in VEREDICTOS] \
        + [f"oferta {o['i']}: variante tiene que ser null o el número de una de sus variantes" for o in ofertas
           if o.get("variante") is not None and not (isinstance(o["variante"], int) and 0 <= o["variante"] < variantes[o["i"]])]


def pares(ml: dict, c1688: dict, solo: set[str] | None = None) -> list[dict]:
    """Un caso por foto de Mercado Libre que trajo ofertas: la publicación y sus ofertas de 1688.
    `solo`: las fotos que hacen falta (las de los líderes de productos que llegaron hasta acá)."""
    casos = []
    for busqueda, captura in c1688.items():
        if captura.get("fuente") != "imagen":
            continue
        de_la_foto = {C.en_jpg(p["imagen"]): p for p in (ml.get(busqueda) or {}).get("publicaciones", []) if p.get("imagen")}
        for foto in captura["imagenes"]:
            if solo is not None and foto not in solo:
                continue
            ofertas = [o for o in captura["ofertas"] if o["imagen_ml"] == foto and o.get("imagen")]
            if ofertas and foto in de_la_foto:
                casos.append({"busqueda": busqueda, "foto": foto, "publicacion": de_la_foto[foto], "ofertas": ofertas})
    return casos


def juzgar(juez, caso: dict, traza: list) -> dict | None:
    foto = imagen(caso["foto"])
    vistas = [(o, imagen(o["imagen"])) for o in caso["ofertas"]]
    vistas = [(o, i) for o, i in vistas if i]
    if not foto or not vistas:
        return None
    p = caso["publicacion"]
    contenido = [{"type": "text", "text": f"{SKILL.read_text(encoding='utf-8')}\n\n---\n\nPUBLICACIÓN DE MERCADO LIBRE\n"
                                          f"Título: {p['titulo']}\nPrecio: ${p['precio']:,} pesos argentinos\nFoto:"}, foto]
    for n, (o, i) in enumerate(vistas):
        lista = "".join(f"\n  {k}. {v['nombre']} (¥{v['precio_cny']})" for k, v in enumerate(o.get("variantes") or []))
        contenido += [{"type": "text", "text": f"OFERTA {n} DE 1688\nTítulo: {o['titulo']}\nPrecio desde: ¥{o['precio_cny']}"
                                               f"\nVariantes:{lista or ' no lista'}\nFoto:"}, i]
    contenido.append({"type": "text", "text": "Respondé SOLO con el JSON de la salida."})
    cuantas = [len(o.get("variantes") or []) for o, _ in vistas]
    d = con_reintento(juez, contenido, lambda x: errores(x, cuantas), traza, f"M {caso['busqueda']}", pensar=False)
    if errores(d, cuantas):
        return None
    entero = lambda x: x if isinstance(x, int) and x >= 1 else 1
    return {"producto": d.get("producto"), "titulo_ml": p["titulo"], "precio_ml": p["precio"], "unidades_ml": entero(d.get("unidades_ml")),
            "ofertas": {vistas[o["i"]][0]["id"]: {"veredicto": o["veredicto"], "que_es": o.get("que_es"), "variante": o.get("variante"),
                                                  "unidades": entero(o.get("unidades"))}
                        for o in d["ofertas"]}}


SKILL_COMPETIDORES = RAIZ / "skills/juzgar_equivalencia/SKILL.md"


def juzgar_con_marca(cliente, que_traer: str, para_que: str, publicaciones: list[dict], traza: list) -> dict[str, str | None]:
    """Los títulos de `publicaciones` que compiten con lo propuesto, cada uno con su marca reconocida (o None)."""
    lineas = "\n".join(f"[{i}] {x['titulo']} | ${x.get('precio') or '?'}" for i, x in enumerate(publicaciones))
    prompt = (f"{SKILL_COMPETIDORES.read_text(encoding='utf-8')}\n\n---\n\nPROPUESTA: {que_traer}\nPARA QUÉ: {para_que}\n\n"
              f"PUBLICACIONES\n{lineas}\n\nRespondé SOLO con el JSON de la salida.")
    en_rango = lambda i: isinstance(i, int) and 0 <= i < len(publicaciones)

    def validar(d):
        filas = d.get("publicaciones") or []
        if len(filas) != len(publicaciones) or any(not en_rango(x.get("i")) for x in filas):
            return {"publicaciones": [f"tiene que haber una entrada por cada una de las {len(publicaciones)} publicaciones, con su i"]}
        return {}
    d = con_reintento(cliente, prompt, validar, traza, f"equivalencia {que_traer[:30]}")
    if validar(d):
        raise ValueError("el juez de competidores no devolvió una entrada por publicación")
    return {publicaciones[x["i"]]["titulo"]: x.get("marca") or None for x in d["publicaciones"] if x.get("compite") is True}


MODELO_DE_COMPETIDORES = "claude-haiku-5-5"   # leer 30 títulos y decir cuáles compiten no necesita visión: 20 veces más barato
MAX_PUBLICACIONES = 30              # las que más vendieron de la búsqueda: entre ellas están los líderes


def competidores(juez, particion: str, previos: dict, traza: list) -> dict:
    """Por producto, los títulos de su búsqueda en Mercado Libre que compiten con él (skills/juzgar_equivalencia):
    los primeros de una búsqueda suelen ser otra cosa, y de ahí salen los líderes, la foto y el precio."""
    emprendido = json.loads((RAIZ / f"data/serendipia/emprender_{particion}.json").read_text(encoding="utf-8"))
    ml = C.capturas("captura_ml_*.json")
    faltan = [p for s in emprendido["segmentos"] if s.get("comparten") for p in s.get("productos", [])
              if p["id"] not in previos and (p.get("restriccion") or {}).get("regimen") != "prohibido" and C.locales(ml.get(p["busqueda_ml"]))]

    fallas = []

    def uno(p):
        pubs = sorted(C.locales(ml[p["busqueda_ml"]]), key=lambda x: -x["vendidos"])[:MAX_PUBLICACIONES]
        try:
            return juzgar_con_marca(juez, p["producto"], p["como"], pubs, traza)
        except Exception as e:
            fallas.append(f"{type(e).__name__}: {str(e)[:200]}")
            return None                              # queda sin juzgar: se reintenta al volver a correr
    juzgados = en_paralelo(uno, faltan)
    for f in sorted(set(fallas))[:5]:
        print(f"  competidores sin juzgar ({fallas.count(f)}): {f}")
    return {**previos, **{p["id"]: t for p, t in zip(faltan, juzgados) if t is not None}}


def fotos_a_juzgar(particion: str, compiten: dict, fotos: dict) -> set[str]:
    """Las fotos de los productos a los que solo les falta este juicio: no se gasta en lo ya descartado."""
    emprendido = json.loads((RAIZ / f"data/serendipia/emprender_{particion}.json").read_text(encoding="utf-8"))
    ml = C.capturas("captura_ml_*.json")
    productos = {p["id"]: p for s in emprendido["segmentos"] for p in s.get("productos") or []}
    faltan = set()
    for g in C.converger(emprendido, ml, C.capturas_1688(), {"cny_por_usd": 1.0, "ars_por_usd": 1.0}, fotos, None, compiten)["grupos"]:
        for fila in g["productos"]:
            if fila["estado"] == "falta dato" and "juzgar si las ofertas" in fila["motivo"]:
                p = productos[fila["id"]]
                de = compiten.get(p["id"])
                faltan |= set(C.fotos_de(C.sin_marca(C.lideres(ml[p["busqueda_ml"]], de), de)))
    return faltan


def emparejar(juez, particion: str) -> dict:
    destino = RAIZ / f"data/serendipia/emparejados_{particion}.json"
    previo = json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else {}
    fotos = dict(previo.get("fotos", {})) if previo.get("version") == VERSION else {}
    ya = previo.get("competidores", {}) if previo.get("version_competidores") == VERSION_COMPETIDORES else {}
    lector, traza, traza_c = Claude(MODELO_DE_COMPETIDORES), [], []
    compiten = competidores(lector, particion, ya, traza_c)
    casos = [c for c in pares(C.capturas("captura_ml_*.json"), C.capturas_1688(), fotos_a_juzgar(particion, compiten, fotos)) if c["foto"] not in fotos]
    for caso, juicio in zip(casos, en_paralelo(lambda c: juzgar(juez, c, traza), casos)):
        if juicio:
            fotos[caso["foto"]] = {"busqueda": caso["busqueda"], **juicio}
    salida = {"version": VERSION, "version_competidores": VERSION_COMPETIDORES, "juez": juez.modelo, "juez_de_competidores": lector.modelo,
              "costo": costo(traza, juez.modelo), "costo_competidores": costo(traza_c, lector.modelo), "competidores": compiten, "fotos": fotos}
    # lo gastado en todas las corridas de esta partición (cada corrida solo juzga lo nuevo)
    salida["costo_acumulado_usd"] = round((previo.get("costo_acumulado_usd") or 0) + salida["costo"]["usd"] + salida["costo_competidores"]["usd"], 4)
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    v = [o["veredicto"] for f in fotos.values() for o in f["ofertas"].values()]
    print(f"{len(compiten)} productos con sus competidores; {len(fotos)} fotos juzgadas ({len(casos)} nuevas): "
          + ", ".join(f"{k} {v.count(k)}" for k in VEREDICTOS) + f"; USD {salida['costo']['usd']} + {salida['costo_competidores']['usd']}")
    return salida


if __name__ == "__main__":
    emparejar(Claude(MODELO), sys.argv[1] if len(sys.argv) > 1 else "escala_dev")
