"""La parte convergente: lo que chequea un importador antes de traer algo, con datos.

Por cada grupo identificable con sus productos (harness/emprender.py), del supuesto que más barato
tira la idea al más caro de verificar:

    1 restricciones   ¿se puede traer? Prohibido descarta; con trámite sigue y queda como riesgo.
    2 demanda         ¿se paga por resolver este problema? Votos con los pies: lo que vendieron los
                      líderes de TODOS los productos que lo resuelven (la demanda es del problema,
                      no de un producto).
    3 saturación      ¿hay lugar? Las ventas de los líderes no están concentradas en uno o dos, y
                      los líderes no acumulan tantas reseñas que un recién llegado no los alcance.
    4 proveedor       ¿está en 1688? Búsqueda por imagen con la foto de los líderes
                      (harness/proveedores.py); solo cuentan las ofertas que un modelo con visión
                      juzgó el mismo producto (harness/emparejar.py), en la variante que coincide.
    5 pedido mínimo   lo que pide el proveedor contra lo que vende un competidor típico.
    6 rentabilidad    precio en Mercado Libre contra costo puesto (flete, arancel, tasa de
                      estadística, comisión, impuestos, publicidad y devoluciones), con el precio
                      del escalón de cantidad que corresponde al primer lote.

2, 3 y 6 son el checklist de investigación de producto de Jungle Scout (demanda de los 10 líderes,
ventas repartidas, líderes con menos de 500 reseñas, margen) adaptado a lo que Mercado Libre
muestra; 1, 4 y 5 son práctica de importadores (iProfesional, 16/7/2026). Lo que pasa todo sale
como hipótesis y se ordena por ganancia esperada del primer lote ponderada por riesgo.

    python -m harness.converger escala_dev
"""

from __future__ import annotations

import json
import os
import math
import statistics
import sys

from harness import costo_puesto as U
from harness.costo_puesto import margen
from harness.emprender import enunciado
from harness.voces import RAIZ

LIDERES = 10                    # Jungle Scout mira los 10 primeros de la búsqueda
DEMANDA_MINIMA = int(os.environ.get("DEMANDA_MINIMA") or 3000)   # (la variable de entorno es solo para informar el resultado sin el piso)
                                # unidades vendidas entre los líderes (Jungle Scout: 3.000 por mes entre los 10 primeros).
                                # Mercado Libre muestra el acumulado de cada publicación, no el mes: es un piso más laxo, y se declara
HHI_CONCENTRADO = 2500          # índice de Herfindahl-Hirschman de las ventas de los líderes: arriba de 2.500 el mercado está
                                # altamente concentrado (guías de fusiones DOJ/FTC 2010; las de 2023 bajan a 1.800). Es el
                                # "ventas repartidas, no dominadas por uno o dos" de Jungle Scout, con un umbral establecido
MIN_LIDERES_PARA_HHI = 4        # con 3 vendedores o menos el índice supera 2.500 aunque vendan parejo (3 iguales dan 3.333): ahí no
                                # mide concentración sino que hay pocos, que es lo contrario de un mercado saturado
MAX_RESENAS = 500               # Jungle Scout: los líderes tienen menos de 500 reseñas; se mira el líder típico (mediana)
ARANCEL = (0.20, 0.35)          # derecho de importación base y alto: arancel externo común del Mercosur para bienes de consumo
                                # final (20%) y el máximo de textiles, calzado y juguetes (35%). SUPUESTO: se confirma por
                                # posición arancelaria al cotizar
FOTOS_POR_PRODUCTO = 2          # las fotos de los dos líderes: una sola puede ser un combo o una foto de ambiente
# El primer lote es lo que vendió un competidor típico (mediana de los líderes), con el tope del modelo de costos
# (U.UNIDADES_MAX_PRIMER_LOTE). SUPUESTO: Mercado Libre no dice en cuánto tiempo se vendieron.


# Lo que vio cada corrida guardada: las capturas que existían cuando corrió (y, si cambiaron después, sus
# emparejamientos). Así una corrida vieja se reproduce igual aunque se agreguen capturas. Una corrida que
# no está usa todo lo que hay.
VIO = RAIZ / "data/serendipia/capturas_por_corrida.json"


def vio(corrida: str | None) -> dict:
    return json.loads(VIO.read_text(encoding="utf-8")).get(corrida, {}) if corrida and VIO.exists() else {}


def archivos(patron: str, corrida: str | None = None) -> list:
    todos = sorted((RAIZ / "data/capturas").glob(patron))
    vistas = vio(corrida).get("capturas")
    return [f for f in todos if f.name in vistas] if vistas else todos


def capturas(patron: str, corrida: str | None = None) -> dict:
    juntas = {}
    for f in archivos(patron, corrida):
        juntas.update(json.loads(f.read_text(encoding="utf-8"))["busquedas"])
    return juntas


def resenas_capturadas(corrida: str | None = None) -> dict:
    """URL de una publicación de Mercado Libre -> cuántas reseñas tiene, de las capturas de reseñas de los líderes."""
    return {u: n for f in archivos("captura_resenas_*.json", corrida)
            for u, n in json.loads(f.read_text(encoding="utf-8"))["resenas"].items()}


def cambios(particion: str = "*") -> dict | None:
    """Los tipos de cambio (yuanes y pesos por dólar) de la captura de 1688 más reciente de esa partición (la de
    esa corrida), que salen de API ese día; sin partición o si no hay captura propia, la más reciente de todas."""
    propias = sorted((RAIZ / "data/capturas").glob(f"captura_1688_fotos_{particion}_2*.json"))
    todos = [json.loads(f.read_text(encoding="utf-8")).get("cambios")
             for f in propias or sorted((RAIZ / "data/capturas").glob("captura_1688_fotos_*.json"))]
    return next((c for c in reversed(todos) if c), None)


def guardado(nombre: str, campo: str) -> dict:
    f = RAIZ / nombre
    return json.loads(f.read_text(encoding="utf-8")).get(campo, {}) if f.exists() else {}


def en_jpg(imagen: str) -> str:
    """La miniatura .webp del listado no la lee 1688; la misma foto en .jpg sí (probado el 2/12)."""
    return imagen.replace("/D_Q_NP_", "/D_NQ_NP_").replace("-E.webp", "-F.jpg").replace(".webp", ".jpg")


def locales(captura: dict | None) -> list[dict]:
    """Las publicaciones con stock local, no patrocinadas y con precio."""
    return [p for p in (captura or {}).get("publicaciones", []) if p.get("precio") and p.get("url") and not p.get("internacional")]


def lideres(captura: dict | None, compiten: list[str] | dict | None = None) -> list[dict]:
    """Las que más vendieron. Con `compiten` (los títulos que un juez dijo que son lo propuesto o un sustituto,
    harness/emparejar.py), solo esas: los primeros de una búsqueda suelen ser otra cosa (la funda, no el kit
    para sujetarla)."""
    pubs = [p for p in locales(captura) if compiten is None or p["titulo"] in compiten]
    return sorted(pubs, key=lambda p: -p["vendidos"])[:LIDERES]


def sin_marca(lid: list[dict], compiten: list[str] | dict | None) -> list[dict]:
    """Los líderes que no son de una marca reconocida (el juez de competidores la anota): un genérico importado
    no se vende al precio de Bosch, así que la foto y el precio de referencia salen de estos."""
    marcas = compiten if isinstance(compiten, dict) else {}
    return [x for x in lid if not marcas.get(x["titulo"])]


def fotos_de(lid: list[dict]) -> list[str]:
    """Las fotos con las que se busca en 1688: las de los FOTOS_POR_PRODUCTO líderes que tienen foto."""
    return [en_jpg(x["imagen"]) for x in lid if (x.get("imagen") or "").startswith("http")][:FOTOS_POR_PRODUCTO]


def capturas_1688(corrida: str | None = None) -> dict:
    """Las búsquedas por imagen, juntando las fotos y ofertas de una misma búsqueda capturadas en días distintos."""
    juntas = {}
    for f in archivos("captura_1688_fotos_*.json", corrida):
        for b, c in json.loads(f.read_text(encoding="utf-8"))["busquedas"].items():
            j = juntas.setdefault(b, {"fuente": "imagen", "imagenes": [], "ofertas": []})
            j["imagenes"] += [i for i in c["imagenes"] if i not in j["imagenes"]]
            j["ofertas"] += c["ofertas"]
    return juntas


def hhi(ventas: list[int]) -> float | None:
    total = sum(ventas)
    return round(sum((v / total * 100) ** 2 for v in ventas)) if total else None


# --- 4 y 5 · El proveedor: mismo producto, variante que coincide, escalón del lote --------------

def precio_por_cantidad(o: dict, variante: int | None, cantidad: int) -> dict | None:
    """Precio en yuanes de una oferta comprando `cantidad`: el de la variante que coincide (si el juez la ubicó;
    si no, el rango entre la más barata y la más cara), con el descuento del escalón que alcanza esa cantidad.
    Devuelve chico (primer escalón), lote (el de `cantidad`) y mejor (último escalón)."""
    escalones = sorted((e for e in o.get("escalones") or [] if e.get("precio_cny") and e.get("desde")), key=lambda e: e["desde"])
    minimo = escalones[0]["desde"] if escalones else (o.get("pedido_minimo") or 1)
    variantes = [v for v in o.get("variantes") or [] if v.get("precio_cny")]
    if variante is not None and variante < len(o.get("variantes") or []) and (o["variantes"][variante] or {}).get("precio_cny"):
        bajo = alto = o["variantes"][variante]["precio_cny"]
    elif variantes:
        bajo, alto = min(v["precio_cny"] for v in variantes), max(v["precio_cny"] for v in variantes)
    elif o.get("precio_cny"):
        bajo, alto = o["precio_cny"], o.get("precio_max_cny") or o["precio_cny"]
    else:
        return None
    primero = escalones[0]["precio_cny"] if escalones else None

    def descuento(q):          # el precio de las variantes es el del primer escalón
        if not escalones:
            return 1.0
        return max((e for e in escalones if e["desde"] <= q), key=lambda e: e["desde"], default=escalones[0])["precio_cny"] / primero
    return {"minimo": minimo, "chico": alto, "lote": (bajo + alto) / 2 * descuento(cantidad), "mejor": bajo * descuento(float("inf")),
            "escalon": max((e["desde"] for e in escalones if e["desde"] <= cantidad), default=minimo)}


def proveedor(captura: dict | None, juicios: dict, cambio: dict | None, lote: int, fotos: list[str]) -> dict | str:
    """Las ofertas de 1688 juzgadas el mismo producto que alguna de `fotos` (las de los líderes), con su precio
    para un lote de `lote` unidades. Si falta un dato devuelve qué falta; `ofertas` vacío si ninguna es el mismo."""
    if not cambio or not cambio.get("cny_por_usd"):
        return "el tipo de cambio"
    buscadas = [f for f in fotos if f in (captura or {}).get("imagenes", [])]
    if not buscadas:
        return "buscarlo por imagen en 1688"
    juzgadas = [f for f in buscadas if f in juicios]
    if not juzgadas:
        return "juzgar si las ofertas de 1688 son el mismo producto"
    mismas = []
    for o in captura["ofertas"]:
        if o.get("imagen_ml") not in juzgadas:
            continue
        j = juicios[o["imagen_ml"]]["ofertas"].get(str(o["id"]))
        precio = precio_por_cantidad(o, j.get("variante"), lote) if j and j["veredicto"] == "mismo" else None
        if precio:
            # la publicación de Mercado Libre puede ser un pack y la oferta la unidad (o al revés): se lleva a lo que vende Mercado Libre
            packs = max(1, int(juicios[o["imagen_ml"]].get("unidades_ml") or 1)) / max(1, int(j.get("unidades") or 1))
            precio = {**precio, **{k: precio[k] * packs for k in ("chico", "lote", "mejor")}, "unidades_por_venta": packs}
            mismas.append({**precio, "foto": o["imagen_ml"], "id": o["id"], "titulo": o["titulo"], "proveedor": o.get("proveedor"), "tipo": o.get("tipo"),
                           "antiguedad": o.get("antiguedad"), "vendidos": o.get("vendidos"), "peso_kg": o.get("peso_kg")})
    alcanzables = [m for m in mismas if m["minimo"] <= lote]
    usd = lambda cny: round(cny / cambio["cny_por_usd"], 2)
    salida = {"fotos_juzgadas": len(juzgadas), "ofertas_vistas": sum(len(juicios[f]["ofertas"]) for f in juzgadas),
              "mismo_producto": len(mismas), "ofertas": alcanzables,
              "minimo_mas_bajo": min((m["minimo"] for m in mismas), default=None)}
    if alcanzables:
        mejor = min(alcanzables, key=lambda m: m["lote"])
        salida.update({"fob_usd": [usd(min(m["mejor"] for m in alcanzables)), usd(statistics.median(m["lote"] for m in alcanzables)),
                                   usd(max(m["chico"] for m in alcanzables))], "ejemplo": mejor})
    return salida


# --- Los chequeos de un producto ----------------------------------------------------------------

def converger_producto(p: dict, ml: dict, c1688: dict, cambio: dict | None, juicios: dict | None = None, resenas: dict | None = None,
                       compiten: list[str] | dict | None = None) -> dict:
    """Chequeos 1 y 3 a 6 de un producto. Devuelve estado, en qué se detuvo y la evidencia."""
    ev = {"restriccion": p.get("restriccion") or {}}
    r = ev["restriccion"]

    def fin(estado, en, motivo):
        return {"estado": estado, "en": en, "motivo": motivo, "evidencia": ev}
    if r.get("regimen") == "prohibido":
        return fin("descartado", "1 restricciones", f"prohibido: {r.get('por_que')}")
    captura = ml.get(p["busqueda_ml"])
    if captura is None or captura.get("error"):          # no capturada, o la captura falló: no es "nadie lo vende"
        return fin("falta dato", "3 saturación", "falta capturar su búsqueda en Mercado Libre")
    lid = lideres(captura, compiten)
    if not lid:
        return fin("falta dato", "3 saturación", "nadie vende lo propuesto con stock local: no hay precio de referencia; el experimento es una preventa")
    ventas = [x["vendidos"] for x in lid]
    con_resenas = [resenas[x["url"]] for x in lid if resenas and resenas.get(x["url"]) is not None]
    ev["mercado_libre"] = {"lideres": len(lid), "vendidos_de_los_lideres": sum(ventas), "hhi": hhi(ventas),
                           "precio_mediano": int(statistics.median(x["precio"] for x in lid)),
                           "vendidos_del_lider_tipico": int(statistics.median(ventas)),
                           "resenas_del_lider_tipico": int(statistics.median(con_resenas)) if con_resenas else None}
    m = ev["mercado_libre"]
    if m["hhi"] and m["hhi"] > HHI_CONCENTRADO and len(lid) >= MIN_LIDERES_PARA_HHI:
        return fin("descartado", "3 saturación", f"ventas concentradas: HHI {m['hhi']} (> {HHI_CONCENTRADO}); "
                                                  f"los 2 primeros tienen el {round(sum(ventas[:2]) / sum(ventas) * 100)}%")
    if m["resenas_del_lider_tipico"] is not None and m["resenas_del_lider_tipico"] >= MAX_RESENAS:
        return fin("descartado", "3 saturación", f"el líder típico tiene {m['resenas_del_lider_tipico']} reseñas (≥ {MAX_RESENAS})")
    lote = max(1, min(m["vendidos_del_lider_tipico"], U.UNIDADES_MAX_PRIMER_LOTE))
    genericos = sin_marca(lid, compiten)
    m["lideres_de_marca"] = sorted({compiten[x["titulo"]] for x in lid if x not in genericos}) if isinstance(compiten, dict) else []
    if not genericos:
        return fin("falta dato", "4 proveedor", f"los líderes que compiten son todos de marca reconocida ({', '.join(m['lideres_de_marca'])}): "
                                                  "no hay precio de referencia para un genérico")
    prov = proveedor(c1688.get(p["busqueda_ml"]), juicios or {}, cambio, lote, fotos_de(genericos))
    if isinstance(prov, str):
        return fin("falta dato", "4 proveedor", f"falta {prov}")
    ev["proveedor_1688"] = prov
    if not prov["mismo_producto"]:
        return fin("descartado", "4 proveedor", f"ninguna de las {prov['ofertas_vistas']} ofertas de 1688 parecidas a la foto es el mismo producto")
    if not prov["ofertas"]:
        return fin("descartado", "5 pedido mínimo", f"el proveedor que menos pide exige {prov['minimo_mas_bajo']} unidades y el líder típico vendió {lote}")
    volumen = max(p["largo_cm"] * p["ancho_cm"] * p["alto_cm"] / 1e6, 1e-4)
    # el precio de venta es el de las publicaciones cuyo producto se encontró en 1688, no el de toda la búsqueda
    halladas = {o["foto"] for o in prov["ofertas"]}
    m["precio_de_las_halladas"] = int(statistics.median(x["precio"] for x in genericos if en_jpg(x.get("imagen") or "") in halladas))
    m["publicaciones_halladas"] = [x["titulo"] for x in genericos if en_jpg(x.get("imagen") or "") in halladas]
    mg = margen({"fob": prov["fob_usd"], "die": list(ARANCEL), "volumen_m3": volumen}, m["precio_de_las_halladas"], cambio["ars_por_usd"], lote)
    ev["margen"] = mg
    ev["oportunidad"] = oportunidad(mg, lote, ev, cambio)
    base, piso = mg["escenarios"]["base"]["margen_neto_pct"], round(U.MIN_MARGEN_NETO * 100, 1)
    if base < piso:
        return fin("descartado", "6 rentabilidad", f"margen neto base {base}% a ${mg['precio_ars']:,} (referencia del sector: {piso}%); "
                                                    f"costo puesto ${mg['escenarios']['base']['costo_puesto_ars']:,}")
    return fin("hipótesis", None, f"margen neto base {base}%; lote de {lote}")


# --- La oportunidad: ganancia esperada ponderada por riesgo -------------------------------------

def oportunidad(mg: dict, lote: int, ev: dict, cambio: dict) -> dict:
    """Ganancia esperada del primer lote y probabilidad de superar el margen de referencia, con la estimación
    de tres puntos de PERT sobre los escenarios optimista, base y pesimista: media (O + 4B + P) / 6 y desvío
    (O - P) / 6. El puntaje es ganancia esperada por esa probabilidad. Los riesgos que el modelo de costos no
    ve (trámite, pocas ofertas verificadas, reseñas sin medir) se listan aparte: no se inventa un peso para ellos."""
    e = mg["escenarios"]
    ganancia = {k: e[k]["ingreso_neto_ars"] - e[k]["costo_puesto_ars"] for k in e}
    media = (ganancia["optimista"] + 4 * ganancia["base"] + ganancia["pesimista"]) / 6
    desvio = abs(ganancia["optimista"] - ganancia["pesimista"]) / 6
    piso = U.MIN_MARGEN_NETO * mg["precio_ars"]
    prob = (1 - 0.5 * (1 + math.erf((piso - media) / (desvio * math.sqrt(2))))) if desvio else float(media >= piso)
    prov, r, m = ev["proveedor_1688"], ev["restriccion"], ev["mercado_libre"]
    riesgos = ([f"trámite ante {r.get('organismo')}"] if r.get("regimen") == "tramite" else []) \
        + (["una sola oferta verificada en 1688"] if len(prov["ofertas"]) == 1 else []) \
        + ([f"compite con marcas reconocidas ({', '.join(m['lideres_de_marca'])})"] if m.get("lideres_de_marca") else []) \
        + (["reseñas de los líderes sin medir"] if m["resenas_del_lider_tipico"] is None else [])
    return {"lote": lote, "fob_ars": round(prov["fob_usd"][1] * cambio["ars_por_usd"]),
            "costo_puesto_ars": e["base"]["costo_puesto_ars"], "precio_ars": mg["precio_ars"],
            "ganancia_por_unidad_ars": {k: round(v) for k, v in ganancia.items()},
            "ganancia_esperada_del_lote_ars": round(media * lote), "inversion_ars": e["base"]["costo_puesto_ars"] * lote,
            "retorno_esperado_pct": round(media / e["base"]["costo_puesto_ars"] * 100, 1),
            "probabilidad_de_superar_el_piso": round(prob, 2), "puntaje": round(media * lote * prob), "riesgos": riesgos}


def frase(s: dict) -> str:
    return enunciado({k: str(s[k]).strip().rstrip(".") for k in ("grupo", "quiere", "problema")})


def hipotesis(s: dict, p: dict, r: dict) -> str:
    ev, o = r["evidencia"], r["evidencia"]["oportunidad"]
    x = ev["proveedor_1688"]["ejemplo"]
    riesgos = f" Riesgos: {'; '.join(o['riesgos'])}." if o["riesgos"] else ""
    return (f"Conviene importar {o['lote']} unidades de «{p['producto']}» de 1688 (≈ ${o['fob_ars']:,} cada una en origen, "
            f"${o['costo_puesto_ars']:,} puesta en Argentina; p. ej. oferta {x['id']}, desde {x['minimo']} unidades) y venderlo a "
            f"≈ ${o['precio_ars']:,} en Mercado Libre a {frase(s)}. Ganancia esperada del lote: ${o['ganancia_esperada_del_lote_ars']:,} "
            f"sobre ${o['inversion_ars']:,} invertidos ({o['retorno_esperado_pct']}%); probabilidad de superar el margen de "
            f"referencia: {round(o['probabilidad_de_superar_el_piso'] * 100)}%.{riesgos}")


def converger(emprendido: dict, ml: dict, c1688: dict, cambio: dict | None, juicios: dict | None = None, resenas: dict | None = None,
              competidores: dict | None = None) -> dict:
    """`competidores`: por producto, los títulos de su búsqueda que compiten con él. Sin eso (None) cuentan todos."""
    de = (lambda p: competidores.get(p["id"])) if competidores is not None else (lambda p: None)
    salida, ranking = [], []
    for s in emprendido["segmentos"]:
        if not s.get("comparten") or not s.get("productos"):
            continue
        prods = [p for p in s["productos"] if (p.get("restriccion") or {}).get("regimen") != "prohibido"]
        sin_captura = [p["busqueda_ml"] for p in prods if p["busqueda_ml"] not in ml or ml[p["busqueda_ml"]].get("error")]
        sin_juicio = [p["id"] for p in prods if competidores is not None and p["id"] not in competidores]
        vistos, demanda = set(), 0
        for p in prods:                              # una publicación que compite con dos productos del grupo se cuenta una vez
            for x in lideres(ml.get(p["busqueda_ml"]), de(p) if p["id"] not in sin_juicio else None):
                if x["url"] not in vistos:
                    vistos.add(x["url"])
                    demanda += x["vendidos"]
        grupo = {"id": s["id"], "enunciado": frase(s), "personas_del_grupo": s["personas_del_grupo"],
                 "demanda_del_problema": demanda, "productos": []}
        if sin_captura:
            grupo["estado"] = "falta dato: capturar en Mercado Libre " + ", ".join(sin_captura)
        elif demanda < DEMANDA_MINIMA:
            grupo["estado"] = f"descartado en 2 demanda: los líderes de sus productos vendieron {demanda} (< {DEMANDA_MINIMA})"
        else:
            grupo["estado"] = f"sigue: los líderes de sus productos vendieron {demanda}"
        for p in s["productos"]:
            if p["id"] in sin_juicio:
                r = {"estado": "falta dato", "en": "3 saturación", "motivo": "falta juzgar qué publicaciones de su búsqueda compiten con él", "evidencia": {}}
            else:
                r = converger_producto(p, ml, c1688, cambio, juicios, resenas, de(p))
            if r["estado"] != "descartado" and grupo["estado"].startswith("descartado"):
                r = {**r, "estado": "descartado", "en": "2 demanda", "motivo": grupo["estado"]}
            fila = {"id": p["id"], "producto": p["producto"], "busqueda_ml": p["busqueda_ml"], **r}
            if r["estado"] == "hipótesis":
                fila["hipotesis"] = hipotesis(s, p, r)
                ranking.append({"id": p["id"], "grupo": s["id"], "puntaje": r["evidencia"]["oportunidad"]["puntaje"], "hipotesis": fila["hipotesis"]})
            grupo["productos"].append(fila)
        salida.append(grupo)
    ranking.sort(key=lambda x: -x["puntaje"])
    return {"particion": emprendido["particion"], "cambios": cambio, "ranking": ranking, "grupos": salida}


def resumen(c: dict) -> str:
    filas = [p for g in c["grupos"] for p in g["productos"]]
    por = {}
    for p in filas:
        clave = p["estado"] + (f" en {p['en']}" if p["en"] else "")
        por[clave] = por.get(clave, 0) + 1
    return f"{len(c['grupos'])} grupos, {len(filas)} productos: " + "; ".join(f"{k}: {v}" for k, v in sorted(por.items()))


if __name__ == "__main__":
    particion = sys.argv[1] if len(sys.argv) > 1 else "escala_dev"
    # con otro piso de demanda (análisis de sensibilidad) la salida va aparte y no pisa la corrida
    corrida = particion + ("" if DEMANDA_MINIMA == 3000 else f"_piso{DEMANDA_MINIMA}")
    emprendido = json.loads((RAIZ / f"data/serendipia/emprender_{particion}.json").read_text(encoding="utf-8"))
    resenas = resenas_capturadas(corrida)
    emparejados = "data/serendipia/" + vio(corrida).get("emparejados", f"emparejados_{particion}.json")
    c = converger(emprendido, capturas("captura_ml_*.json", corrida), capturas_1688(corrida), cambios(particion),
                  guardado(emparejados, "fotos"), resenas or None, guardado(emparejados, "competidores") or None)
    (RAIZ / f"data/serendipia/hipotesis_{corrida}.json").write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
    print(resumen(c))
    for n, h in enumerate(c["ranking"], 1):
        print(f"{n}. [{h['puntaje']:,}] {h['hipotesis']}")
