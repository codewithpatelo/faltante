"""El lienzo se sostiene en lo que cada persona dijo, y el convergente descarta por datos, en orden."""

from harness import converger as C
from harness import emprender as E

TODOS = {"PX": {"busqueda": "afilador"}, "PY": {"busqueda": "piedra de afilar"}}
T = {"PX.o1": {"producto": "PX", "quiere_lograr": "afilar rápido", "dolor": "pierde el ángulo", "teme": "", "ganancia": "", "compara_con": "", "situacion": ""},
     "PX.o2": {"producto": "PX", "quiere_lograr": "", "dolor": "", "teme": "arruinar el filo", "ganancia": "", "compara_con": "", "situacion": ""},
     "PY.o1": {"producto": "PY", "quiere_lograr": "", "dolor": "tarda mucho", "teme": "", "ganancia": "queda como nuevo", "compara_con": "", "situacion": ""},
     "PY.o2": {"producto": "PY", "quiere_lograr": "", "dolor": "se resbala", "teme": "", "ganancia": "", "compara_con": "", "situacion": ""}}
LIENZO = {"comparten": True, "grupo": "g", "quiere": "q", "problema": "p", "personas": list(T),
          "lienzo": {"jobs": [{"texto": "afilar", "personas": ["PX.o1"]}],
                     "pains": [{"texto": "pierde el ángulo", "personas": ["PX.o1"]}, {"texto": "tarda", "personas": ["PY.o1"]}],
                     "gains": [{"texto": "como nuevo", "personas": ["PY.o1"]}]}}


def test_el_lienzo_necesita_enunciado_con_voces_de_dos_busquedas_y_cada_item_lo_cita_quien_lo_dijo():
    assert E.errores_de_lienzo(LIENZO, set(T), T, TODOS) == []
    una_busqueda = {**LIENZO, "personas": ["PX.o1", "PX.o2"]}
    assert any("búsquedas" in e for e in E.errores_de_lienzo(una_busqueda, set(T), T, TODOS))
    gain_de_quien_no_lo_dijo = {**LIENZO, "lienzo": {**LIENZO["lienzo"], "gains": [{"texto": "x", "personas": ["PX.o1"]}]}}
    assert any("no tiene ganancia" in e for e in E.errores_de_lienzo(gain_de_quien_no_lo_dijo, set(T), T, TODOS))
    un_solo_pain = {**LIENZO, "lienzo": {**LIENZO["lienzo"], "pains": LIENZO["lienzo"]["pains"][:1]}}
    assert any("al menos 2 pains" in e for e in E.errores_de_lienzo(un_solo_pain, set(T), T, TODOS))


def test_una_cita_invalida_se_saca_y_el_item_que_se_queda_sin_nadie_tambien():
    sucio = {**LIENZO, "lienzo": {**LIENZO["lienzo"], "gains": [{"texto": "x", "personas": ["PX.o1", "ZZ.o9"]}]}}
    assert E.sin_citas_invalidas(sucio, set(T), T)["lienzo"]["gains"] == []
    assert len(E.sin_citas_invalidas(sucio, set(T), T)["lienzo"]["pains"]) == 2


def producto(**cambios):
    return {"id": "S1.P1", "producto": "guía de ángulo", "categoria": "cocina", "como": "fija el ángulo", "alivia": [0],
            "busqueda_ml": "guia angulo", "busqueda_1688": "磨刀角度", "largo_cm": 10, "ancho_cm": 5, "alto_cm": 3,
            "restriccion": {"regimen": "libre"}, **cambios}


def test_los_productos_son_un_conjunto_de_sustitutos_de_categorias_distintas_que_alivian_un_pain_del_lienzo():
    tres = [producto(), producto(busqueda_ml="b", categoria="ferretería"), producto(busqueda_ml="c")]
    assert E.errores_de_productos({"productos": tres}, LIENZO["lienzo"]) == []
    assert E.errores_de_productos({"productos": tres[:2]}, LIENZO["lienzo"])                               # menos de 3
    assert E.errores_de_productos({"productos": [producto(), producto(busqueda_ml="b"), producto(busqueda_ml="c")]}, LIENZO["lienzo"])  # una sola categoría
    assert E.errores_de_productos({"productos": tres[:2] + [producto(busqueda_ml="c", alivia=[7])]}, LIENZO["lienzo"])   # pain que no existe
    assert E.errores_de_productos({"productos": tres[:2] + [producto(busqueda_ml="c", busqueda_1688="knife guide")]}, LIENZO["lienzo"])  # sin chino


def pubs(*vendidos, precio=20000):
    return {"publicaciones": [{"titulo": f"p{n}", "url": f"u{n}", "precio": precio, "vendidos": v, "internacional": 0} for n, v in enumerate(vendidos)]}


CAMBIO = {"cny_por_usd": 7.0, "ars_por_usd": 1500.0}
OFERTAS = {"磨刀角度": {"ofertas": [{"id": "1", "titulo": "o", "precio_cny": 5.0, "pedido_minimo": 50, "vendidos": 900},
                                {"id": "2", "titulo": "o", "precio_cny": 7.0, "pedido_minimo": 100, "vendidos": 100}]}}


def test_el_convergente_descarta_en_orden_prohibido_concentrado_sin_margen_y_pedido_minimo():
    repartido = {"guia angulo": pubs(500, 500, 400, 300, 300)}
    assert C.converger_producto(producto(restriccion={"regimen": "prohibido", "por_que": "x"}), repartido, OFERTAS, CAMBIO)["en"] == "1 restricciones"
    assert C.converger_producto(producto(), {"guia angulo": pubs(10000, 100, 100)}, OFERTAS, CAMBIO)["en"] == "3 saturación"
    assert C.converger_producto(producto(), {"guia angulo": pubs(500, 500, 400, 300, 300, precio=1500)}, OFERTAS, CAMBIO)["en"] == "4 rentabilidad"
    assert C.converger_producto(producto(), {"guia angulo": pubs(50, 50, 40, 30, 30)}, OFERTAS, CAMBIO)["en"] == "5 pedido mínimo"
    bien = C.converger_producto(producto(), repartido, OFERTAS, CAMBIO)
    assert bien["estado"] == "hipótesis" and bien["evidencia"]["proveedor_1688"]["pedido_minimo"] == 75


def test_lo_que_falta_capturar_queda_como_falta_dato_y_no_como_hipotesis():
    assert C.converger_producto(producto(), {}, OFERTAS, CAMBIO)["estado"] == "falta dato"
    assert C.converger_producto(producto(), {"guia angulo": pubs(500, 500, 400, 300, 300)}, {}, CAMBIO)["motivo"].startswith("falta capturar su búsqueda en 1688")


def test_la_demanda_es_del_problema_suma_los_lideres_de_todos_los_productos_del_grupo():
    seg = {"id": "S1", **{k: LIENZO[k] for k in ("comparten", "grupo", "quiere", "problema")}, "personas_del_grupo": 4,
           "productos": [producto(), producto(id="S1.P2", busqueda_ml="piedra")]}
    ml = {"guia angulo": pubs(1000, 900), "piedra": pubs(800, 700)}
    g = C.converger({"particion": "x", "segmentos": [seg]}, ml, OFERTAS, CAMBIO)["grupos"][0]
    assert g["demanda_del_problema"] == 3400 and g["estado"].startswith("sigue")
    poco = C.converger({"particion": "x", "segmentos": [seg]}, {"guia angulo": pubs(1000, 900), "piedra": pubs(100)}, OFERTAS, CAMBIO)["grupos"][0]
    assert poco["estado"].startswith("descartado en 2 demanda") and all(p["estado"] == "descartado" for p in poco["productos"])
    assert not E.CHINO.search("guia") and C.hhi([10000, 100, 100]) > C.HHI_CONCENTRADO > C.hhi([500, 500, 400, 300, 300])


def test_el_tipo_de_cambio_entra_como_dato_y_mueve_el_margen():
    repartido = {"guia angulo": pubs(500, 500, 400, 300, 300, precio=4000)}
    barato = C.converger_producto(producto(), repartido, OFERTAS, {"cny_por_usd": 7.0, "ars_por_usd": 800.0})
    caro = C.converger_producto(producto(), repartido, OFERTAS, {"cny_por_usd": 7.0, "ars_por_usd": 4000.0})
    assert barato["evidencia"]["margen"]["escenarios"]["base"]["margen_neto_pct"] > caro["evidencia"]["margen"]["escenarios"]["base"]["margen_neto_pct"]
    assert caro["en"] == "4 rentabilidad"
    assert C.converger_producto(producto(), repartido, OFERTAS, None)["estado"] == "falta dato"
