"""Costo puesto en Argentina y margen vendiendo en Mercado Libre.

Para un importador Responsable Inscripto: el IVA de importación y las percepciones son
crédito fiscal o pago a cuenta (afectan la caja, no el costo). Todos los supuestos están
acá arriba, con su fuente; los inciertos se prueban en un rango (bajo / base / alto).

Lo usa C6 (harness/chequeos.py). Los FOB de cada oportunidad están en
data/serendipia/fob_<fecha>.json.

Costo puesto por unidad (USD) = FOB + logística integral por m3 x volumen
                                + derecho de importación + tasa de estadística (sobre CIF)
Ingreso neto por unidad (ARS) = (precio / 1,21 (IVA) - comisión ML - envío - IIBB - publicidad)
                                x (1 - devoluciones)

Cada supuesto incierto va como (optimista, base, pesimista), con la fuente de cada extremo. Las
devoluciones se cuentan como unidad perdida (cota conservadora: no se revende).
"""

from __future__ import annotations

# --- Supuestos generales (05/11/2026) ---------------------------------------------------
LOGISTICA_M3 = 450          # USD/m3 integral LCL China->CABA con despacho y entrega (GSI); mínimo 1 m3
FLETE_M3_PARA_CIF = 200     # USD/m3 de flete marítimo dentro de la tarifa, para armar el CIF (DTFU: 180-280 para 1-3 m3)
TASA_ESTADISTICA = 0.03     # 3% del CIF (Decreto 1140/2024; Chilat)
EMBALAJE = 1.15             # volumen extra por caja master (PENDIENTE de fuente)
ESCENARIOS = ("optimista", "base", "pesimista")
SEGURO = (0.003, 0.004, 0.005)       # prima sobre CIF + 10%, carga marítima general 0,3-0,5% (Suaid Global)
COMISION_ML = (0.13, 0.14, 0.15)     # Premium Hogar 13-15% del precio (Jaguar Sheet)
IIBB = (0.03, 0.03, 0.05)            # CABA, comercio minorista, sobre la venta neta de IVA: 3% si el año anterior facturó hasta
                                     # $391.128.000 (un importador que empieza), 5% arriba (Ley 6948, desde junio 2026; Contablix)
PUBLICIDAD = (0.12, 0.18, 0.25)      # Product Ads, ACOS Hogar 12-25%, "bueno" < 18% (Jaguar Sheet); se cobra sobre todas las ventas (producto nuevo, sin ventas orgánicas)
DEVOLUCIONES = (0.05, 0.05, 0.20)    # 5%: tasa de referencia para vendedores de ML (Jaguar Sheet); 20%: e-commerce en general (SaleCycle/Red Stag)
# --- Rentabilidad: contra qué se compara y cómo se arma el primer lote ----------------------
MIN_MARGEN_NETO = 0.0519              # ganancia neta sobre ventas de referencia: Retail (Special Lines), Damodaran, enero 2026; publicidad,
                                      # devoluciones, comisión, impuestos y logística ya se descuentan acá
UNIDADES_MAX_PRIMER_LOTE = 1000       # tope del primer lote
# Envío de Mercado Libre a cargo del vendedor (algoritmodigital.com.ar, septiembre 2026)
PRECIO_DESDE_EL_QUE_EL_ENVIO_ES_GRATIS = 33000   # ARS
ENVIO_DEBAJO_DEL_PISO = 2500          # ARS por unidad (costo fijo: 1.330 a 4.550 según modalidad)
ENVIO_ARRIBA_DEL_PISO = 7000          # ARS por unidad, paquete chico (6.190 a 8.290)
# El tipo de cambio no está acá: sale de API el día de la captura de 1688 (harness/proveedores.py).
# ----------------------------------------------------------------------------------------


def costo_puesto_usd(fob: float, die: float, vol: float, unidades_lote: int | None = None, escenario: int = 1) -> dict:
    """Si se da `unidades_lote`, la logística se reparte con el mínimo de 1 m3 por embarque."""
    vol = vol * EMBALAJE
    vol_cobrado = vol if unidades_lote is None else max(1.0, vol * unidades_lote) / unidades_lote
    cif = fob * (1 + SEGURO[escenario] * 1.1) + FLETE_M3_PARA_CIF * vol_cobrado
    derechos = cif * die
    estadistica = cif * TASA_ESTADISTICA
    logistica = LOGISTICA_M3 * vol_cobrado
    total = fob + logistica + derechos + estadistica
    return {"fob": fob, "logistica": round(logistica, 2), "derechos": round(derechos, 2),
            "estadistica": round(estadistica, 2), "total": round(total, 2)}


def ingreso_neto_ars(precio: float, envio: float, escenario: int = 1) -> float:
    neto_iva = precio / 1.21
    neto = neto_iva - precio * COMISION_ML[escenario] - envio - neto_iva * IIBB[escenario] - precio * PUBLICIDAD[escenario]
    return neto * (1 - DEVOLUCIONES[escenario])


def margen(fob: dict, precio_ars: float, ars_por_usd: float, lote: int | None = None) -> dict:
    """Margen neto sobre el precio en tres escenarios (optimista, base, pesimista: proveedor,
    arancel, comisión, impuestos, publicidad, devoluciones y seguro en su extremo) y el FOB máximo
    que en el escenario base deja la ganancia de referencia del sector: es lo que hay que pedirle
    al proveedor."""
    lote = lote or min(UNIDADES_MAX_PRIMER_LOTE, int(1 / (fob["volumen_m3"] * EMBALAJE)))
    envio = ENVIO_DEBAJO_DEL_PISO if precio_ars < PRECIO_DESDE_EL_QUE_EL_ENVIO_ES_GRATIS else ENVIO_ARRIBA_DEL_PISO
    escenarios = {}
    for k, nombre in enumerate(ESCENARIOS):
        die = fob["die"][0] if k < 2 else fob["die"][1]
        neto = ingreso_neto_ars(precio_ars, envio, k)
        costo = costo_puesto_usd(fob["fob"][k], die, fob["volumen_m3"], lote, k)["total"] * ars_por_usd
        escenarios[nombre] = {"ingreso_neto_ars": round(neto), "costo_puesto_ars": round(costo),
                              "margen_neto_pct": round((neto - costo) / precio_ars * 100, 1)}
    return {"precio_ars": precio_ars, "lote": lote, "envio_ars": envio, "escenarios": escenarios,
            "fob_maximo_usd": fob_maximo(fob, ingreso_neto_ars(precio_ars, envio, 1) - MIN_MARGEN_NETO * precio_ars, lote, ars_por_usd)}


def fob_maximo(fob: dict, costo_max_ars: float, lote: int, ars_por_usd: float) -> float:
    """Despeja el FOB de costo_puesto_usd (escenario base) para que el costo puesto sea `costo_max_ars`."""
    vol = max(1.0, fob["volumen_m3"] * EMBALAJE * lote) / lote
    impuestos = fob["die"][0] + TASA_ESTADISTICA
    costo_max = costo_max_ars / ars_por_usd
    return round((costo_max - LOGISTICA_M3 * vol - FLETE_M3_PARA_CIF * vol * impuestos)
                 / (1 + (1 + SEGURO[1] * 1.1) * impuestos), 2)
