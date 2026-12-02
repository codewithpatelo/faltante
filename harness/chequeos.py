"""Las pruebas que tiene que pasar cada propuesta para que la recomendemos.

Cada chequeo recibe una propuesta y devuelve un Resultado: si pasa, por qué, y los datos
que lo sostienen. El orden y la descripción de cada uno están en `harness/embudo.py`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from statistics import median, quantiles

from scipy.stats import mannwhitneyu

from harness import costo_puesto as cp
from harness import umbrales as U
from harness.voces import sin_acentos


@dataclass
class Resultado:
    pasa: bool
    motivo: str
    datos: dict = field(default_factory=dict)
    condicional: bool = False   # no pasa del todo, pero pasaría si se cumple una condición (C6: un FOB)


# --- Sobre las señales que cita la propuesta ---------------------------------------------

def errores_de_citas(señal: dict, textos: dict[str, str]) -> list[str]:
    """Guardrail: el LLM no puede citar textos que no existen ni inventar fragmentos, y una
    señal tiene que venir de al menos 2 textos distintos."""
    errores, citas = [], señal.get("citas") or []
    if len({c.get("texto") for c in citas}) < 2:
        errores.append("tiene que citar al menos 2 textos distintos")
    for c in citas:
        texto = textos.get(c.get("texto"))
        if texto is None:
            errores.append(f"cita un texto que no existe: {c.get('texto')}")
        elif len(c.get("fragmento", "")) < 4 or sin_acentos(c["fragmento"]) not in sin_acentos(texto):
            errores.append(f"[{c.get('texto')}] el fragmento no está en el texto")
    return errores


# --- Chequeos ------------------------------------------------------------------------------

def guardrail(p) -> Resultado:
    if not p.verifica_citas:
        return Resultado(True, "los baselines no citan textos")
    buenas = [s for s in p.señales if not s["errores"]]
    errores = [e for s in p.señales for e in s["errores"]]
    return Resultado(bool(buenas), "citas verificadas" if buenas else "; ".join(errores))


def c1_dolor(p) -> Resultado:
    v = p.dolor
    if v is None:
        return Resultado(False, "falta medir el dolor (harness/dolor.py, corre con la divergencia)")
    datos = {k: v[k] for k in ("desatendidos", "de", "en_el_control", "p", "productos_con_desatendidos")}
    resumen = f"{v['desatendidos']} de {v['de']} lo tienen sin resolver, contra {v['en_el_control']} en el control (p = {v['p']})"
    if not v["significativo"]:
        return Resultado(False, f"no es más frecuente que en gente al azar: {resumen}", datos)
    if not v["pasa"]:
        return Resultado(False, f"aparece en {v['productos_con_desatendidos']} producto(s), hacen falta {v['hacen_falta']}: es el defecto de un producto", datos)
    return Resultado(True, resumen, datos)


def c3_demanda(p) -> Resultado:
    v = p.vendidos_del_ancla
    return Resultado(v >= U.MIN_VENDIDOS_DEL_ANCLA, f"el producto ancla vende +{v} (mínimo {U.MIN_VENDIDOS_DEL_ANCLA})")


def c4_hueco(p) -> Resultado:
    if p.captura is None:
        return Resultado(False, "falta capturar la búsqueda (scripts/captura_ml.js)")
    if p.equivalentes_juzgados is None:
        return Resultado(False, "falta juzgar qué publicaciones son equivalentes (python -m harness.equivalencias)")
    eq = equivalentes(p)
    venden = [x for x in eq if x["vendidos"] >= U.VENDIDOS_PARA_DECIR_QUE_YA_VENDE]
    datos = {"equivalentes": len(eq), "venden": len(venden),
             "con_alguna_venta": sum(1 for x in eq if x["vendidos"] > 0),
             "ventas_visibles": sum(x["vendidos"] for x in eq),
             "ejemplos_que_venden": [f"{x['titulo'][:70]} (+{x['vendidos']}, ${x['precio']:,})"
                                     for x in sorted(venden, key=lambda x: -x["vendidos"])[:3]]}
    if len(venden) > U.MAX_EQUIVALENTES_QUE_YA_VENDEN:
        return Resultado(False, f"ya atendido: {len(venden)} equivalentes venden +{U.VENDIDOS_PARA_DECIR_QUE_YA_VENDE}", datos)
    return Resultado(True, f"{len(eq)} equivalentes, {len(venden)} venden +{U.VENDIDOS_PARA_DECIR_QUE_YA_VENDE}", datos)


def c5_la_eligen(p) -> Resultado:
    """Si la alternativa ya se ofrece con stock local y a precio razonable, y se vende menos que
    lo que la misma gente compra en su búsqueda de origen, la necesidad no alcanza para que la
    compren: es humo. Las explicaciones rivales (Compra Internacional, precio atípico) se sacan
    antes de comparar."""
    if p.captura is None:
        return Resultado(False, "falta capturar la búsqueda (scripts/captura_ml.js)")
    locales = [x for x in equivalentes(p) if not x.get("internacional") and x.get("precio")]
    if not locales:
        return Resultado(True, "no hay alternativas con stock local: nadie la ofreció todavía")
    comparables = [x for x in locales if x["precio"] <= valla_de_tukey([x["precio"] for x in locales])]
    referencia = [x["vendidos"] for c in p.capturas_de_origen for x in c["publicaciones"] if not x.get("internacional")]
    if not referencia:
        return Resultado(True, "sin la búsqueda de origen capturada no hay con qué comparar")
    valor_p = mannwhitneyu([x["vendidos"] for x in comparables], referencia, alternative="less").pvalue
    datos = {"comparables": len(comparables), "ventas_comparables": sorted(x["vendidos"] for x in comparables),
             "mediana_de_origen": median(referencia), "publicaciones_de_origen": len(referencia), "p": round(valor_p, 4)}
    resumen = (f"{len(comparables)} alternativas con stock local a precio comparable (ventas mediana {median(datos['ventas_comparables'])}) "
               f"contra {len(referencia)} publicaciones de la búsqueda de origen (mediana {datos['mediana_de_origen']}), p = {datos['p']}")
    if valor_p < U.NIVEL_DE_SIGNIFICANCIA:
        return Resultado(False, f"la gente la deja pasar: {resumen}", datos)
    return Resultado(True, resumen, datos)


def valla_de_tukey(xs: list[float]) -> float:
    q1, _, q3 = quantiles(xs, n=4, method="inclusive") if len(xs) > 1 else (xs[0],) * 3
    return q3 + 1.5 * (q3 - q1)


def c6_margen(p) -> Resultado:
    """Al precio que paga la gente. Si ningún equivalente vendió (el caso de un hueco de verdad,
    que C4 deja pasar), el precio no está probado: se usa lo que piden los equivalentes ofrecidos
    y, como mucho, queda condicional; el experimento es probar ese precio. Si ni siquiera se
    ofrece, no hay con qué calcular: condicional a una preventa."""
    precio = precio_de_mercado(p)
    probado = precio is not None
    if not probado:
        precio = precio_pedido(p)
        if precio is None:
            return Resultado(False, "sin precio de referencia: nadie lo ofrece; el experimento es una preventa", condicional=True)
    if p.fob is None:
        return Resultado(False, "sin precio de proveedor: falta cotizarlo", condicional=True)
    m = margen(p.fob, precio)
    base, piso = m["escenarios"]["base"]["margen_neto_pct"], round(U.MIN_MARGEN_NETO * 100, 1)
    a_precio = f"a ${precio:,}" + ("" if probado else " (lo que piden; nadie lo compró todavía)")
    if base >= piso:
        if probado:
            return Resultado(True, f"margen neto base {base}% {a_precio} (referencia del sector: {piso}%)", m)
        return Resultado(False, f"margen neto base {base}% {a_precio}: pasa si la gente paga ese precio", m, condicional=True)
    if m["escenarios"]["optimista"]["margen_neto_pct"] >= piso:
        return Resultado(False, f"margen neto base {base}% {a_precio}; pasa si el FOB es ≤ USD {m['fob_maximo_usd']}",
                         m, condicional=True)
    return Resultado(False, f"margen neto base {base}% {a_precio} (haría falta FOB ≤ USD {m['fob_maximo_usd']})", m)


# --- Ayudas de C4 a C6 -----------------------------------------------------------------------

def equivalentes(p) -> list[dict]:
    """Publicaciones de la búsqueda que reemplazan a lo propuesto, según el juez que no propuso
    (harness/equivalencias.py), sin repetidas y sin los productos ancla (el ancla no compite con
    lo que se les ocurrió a sus compradores)."""
    juzgados = {sin_acentos(t) for t in p.equivalentes_juzgados or []}
    vistos, salida = set(), []
    for x in p.captura["publicaciones"]:
        clave = (sin_acentos(x["titulo"]), x.get("precio"))
        if clave in vistos or clave[0] in p.titulos_ancla:
            continue
        vistos.add(clave)
        if clave[0] in juzgados:
            salida.append(x)
    return salida


def precio_de_mercado(p) -> int | None:
    """Lo que la gente paga: mediana de los equivalentes que vendieron algo. Una publicación
    sin ventas puede pedir cualquier precio, así que no cuenta."""
    if p.captura is None or p.equivalentes_juzgados is None:
        return None
    precios = sorted(x["precio"] for x in equivalentes(p) if x.get("precio") and x["vendidos"] > 0)
    return precios[len(precios) // 2] if precios else None


def precio_pedido(p) -> int | None:
    """Lo que piden los equivalentes, aunque nadie los haya comprado: no prueba que la gente lo
    pague, solo dice a qué precio se ofrece. Primero los que tienen stock local; si solo llega por
    Compra Internacional (el hueco es de acceso), lo que piden esos."""
    if p.captura is None or p.equivalentes_juzgados is None:
        return None
    ofrecidos = [x for x in equivalentes(p) if x.get("precio")]
    locales = [x["precio"] for x in ofrecidos if not x.get("internacional")]
    precios = sorted(locales or [x["precio"] for x in ofrecidos])
    return precios[len(precios) // 2] if precios else None


def margen(fob: dict, precio_ars: float, ars_por_usd: float | None = None, lote: int | None = None) -> dict:
    """Margen neto sobre el precio en tres escenarios (optimista, base, pesimista: proveedor,
    arancel, comisión, impuestos, publicidad, devoluciones y seguro en su extremo) y el FOB máximo
    que en el escenario base deja la ganancia de referencia del sector: es lo que hay que pedirle
    al proveedor."""
    ars_por_usd = ars_por_usd or cp.TIPO_CAMBIO
    lote = lote or min(U.UNIDADES_MAX_PRIMER_LOTE, int(1 / (fob["volumen_m3"] * cp.EMBALAJE)))
    envio = U.ENVIO_DEBAJO_DEL_PISO if precio_ars < U.PRECIO_DESDE_EL_QUE_EL_ENVIO_ES_GRATIS else U.ENVIO_ARRIBA_DEL_PISO
    escenarios = {}
    for k, nombre in enumerate(cp.ESCENARIOS):
        die = fob["die"][0] if k < 2 else fob["die"][1]
        neto = cp.ingreso_neto_ars(precio_ars, envio, k)
        costo = cp.costo_puesto_usd(fob["fob"][k], die, fob["volumen_m3"], lote, k)["total"] * ars_por_usd
        escenarios[nombre] = {"ingreso_neto_ars": round(neto), "costo_puesto_ars": round(costo),
                              "margen_neto_pct": round((neto - costo) / precio_ars * 100, 1)}
    return {"precio_ars": precio_ars, "lote": lote, "envio_ars": envio, "escenarios": escenarios,
            "fob_maximo_usd": fob_maximo(fob, cp.ingreso_neto_ars(precio_ars, envio, 1) - U.MIN_MARGEN_NETO * precio_ars, lote)}


def fob_maximo(fob: dict, costo_max_ars: float, lote: int) -> float:
    """Despeja el FOB de costo_puesto_usd (escenario base) para que el costo puesto sea `costo_max_ars`."""
    vol = max(1.0, fob["volumen_m3"] * cp.EMBALAJE * lote) / lote
    impuestos = fob["die"][0] + cp.TASA_ESTADISTICA
    costo_max = costo_max_ars / cp.TIPO_CAMBIO
    return round((costo_max - cp.LOGISTICA_M3 * vol - cp.FLETE_M3_PARA_CIF * vol * impuestos)
                 / (1 + (1 + cp.SEGURO[1] * 1.1) * impuestos), 2)
