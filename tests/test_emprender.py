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


def pubs(*vendidos, precio=80000, de=""):
    return {"publicaciones": [{"titulo": f"p{n}", "url": f"u{de}{n}", "precio": precio, "vendidos": v, "internacional": 0,
                               "imagen": f"https://http2.mlstatic.com/D_NQ_NP_2X_{n}-F.jpg"} for n, v in enumerate(vendidos)]}


FOTO = "https://http2.mlstatic.com/D_NQ_NP_2X_0-F.jpg"
CAMBIO = {"cny_por_usd": 7.0, "ars_por_usd": 1500.0}


def oferta(id, variantes, escalones, **mas):
    return {"id": id, "titulo": "o", "imagen_ml": FOTO, "precio_cny": min(v for _, v in variantes), "pedido_minimo": escalones[0][0],
            "escalones": [{"desde": d, "precio_cny": c} for d, c in escalones],
            "variantes": [{"nombre": n, "precio_cny": c} for n, c in variantes], **mas}


# la oferta 1 vende dos variantes (la de 28 piezas a ¥10 y la de 68 a ¥40) con descuento desde 100 unidades
OFERTAS = {"guia angulo": {"fuente": "imagen", "imagenes": [FOTO], "ofertas": [
    oferta("1", [("28 piezas", 10.0), ("68 piezas", 40.0)], [(2, 10.0), (100, 8.0)]),
    oferta("2", [("repuesto", 1.0)], [(1, 1.0)])]}}
JUICIOS = {FOTO: {"ofertas": {"1": {"veredicto": "mismo", "variante": 1}, "2": {"veredicto": "otro", "variante": None}}}}
REPARTIDO = {"guia angulo": pubs(500, 500, 400, 300, 300)}


def converge(p=None, ml=REPARTIDO, ofertas=OFERTAS, cambio=CAMBIO, juicios=JUICIOS, resenas=None, compiten=None):
    return C.converger_producto(p or producto(), ml, ofertas, cambio, juicios, resenas, compiten)


def test_el_convergente_descarta_en_orden_y_dice_en_que_chequeo():
    assert converge(producto(restriccion={"regimen": "prohibido", "por_que": "x"}))["en"] == "1 restricciones"
    assert converge(ml={"guia angulo": pubs(10000, 100, 100, 100)})["en"] == "3 saturación"
    assert converge(ml={"guia angulo": pubs(500, 500, 400)})["estado"] == "hipótesis"          # tres que venden parejo no es saturación
    assert converge(resenas={f"u{n}": 900 for n in range(5)})["en"] == "3 saturación"
    solo_otro = {FOTO: {"ofertas": {"1": {"veredicto": "variante", "variante": None}, "2": {"veredicto": "otro", "variante": None}}}}
    assert converge(juicios=solo_otro)["en"] == "4 proveedor"
    pide_mucho = {"guia angulo": {**OFERTAS["guia angulo"], "ofertas": [oferta("1", [("68 piezas", 40.0)], [(5000, 40.0)])]}}
    assert converge(ofertas=pide_mucho)["en"] == "5 pedido mínimo"
    assert converge(ml={"guia angulo": pubs(500, 500, 400, 300, 300, precio=9000)})["en"] == "6 rentabilidad"
    assert converge()["estado"] == "hipótesis"


def test_el_precio_es_el_de_la_variante_que_coincide_con_el_descuento_del_lote():
    # lote = lo que vendió el líder típico (400): alcanza el escalón de 100, 20% más barato
    p = C.precio_por_cantidad(OFERTAS["guia angulo"]["ofertas"][0], 1, 400)
    assert (p["chico"], p["lote"], p["escalon"], p["minimo"]) == (40.0, 32.0, 100, 2)
    assert C.precio_por_cantidad(OFERTAS["guia angulo"]["ofertas"][0], 1, 50)["lote"] == 40.0      # no llega al descuento
    sin_ubicar = C.precio_por_cantidad(OFERTAS["guia angulo"]["ofertas"][0], None, 50)              # no se sabe cuál: el rango
    assert (sin_ubicar["mejor"], sin_ubicar["chico"]) == (8.0, 40.0)
    ev = converge()["evidencia"]["proveedor_1688"]
    assert ev["mismo_producto"] == 1 and ev["fob_usd"][1] == round(32 / 7, 2)                        # el repuesto de ¥1 no cuenta


def test_lo_que_falta_queda_como_falta_dato_y_no_como_hipotesis():
    assert converge(ml={})["estado"] == "falta dato"
    assert converge(ofertas={})["motivo"] == "falta buscarlo por imagen en 1688"
    assert converge(juicios={})["motivo"].startswith("falta juzgar")
    assert converge(cambio=None)["estado"] == "falta dato"
    assert converge(ml={"guia angulo": {"publicaciones": [], "error": "x"}})["motivo"].startswith("falta capturar")


def test_la_demanda_es_del_problema_suma_los_lideres_de_todos_los_productos_del_grupo():
    seg = {"id": "S1", **{k: LIENZO[k] for k in ("comparten", "grupo", "quiere", "problema")}, "personas_del_grupo": 4,
           "productos": [producto(), producto(id="S1.P2", busqueda_ml="piedra")]}
    ml = {"guia angulo": pubs(1000, 900), "piedra": pubs(800, 700, de="b")}
    g = C.converger({"particion": "x", "segmentos": [seg]}, ml, OFERTAS, CAMBIO, JUICIOS)["grupos"][0]
    assert g["demanda_del_problema"] == 3400 and g["estado"].startswith("sigue")
    poco = C.converger({"particion": "x", "segmentos": [seg]}, {"guia angulo": pubs(1000, 900), "piedra": pubs(100, de="b")}, OFERTAS, CAMBIO, JUICIOS)["grupos"][0]
    assert poco["estado"].startswith("descartado en 2 demanda") and all(p["estado"] == "descartado" for p in poco["productos"])
    assert not E.CHINO.search("guia") and C.hhi([10000, 100, 100]) > C.HHI_CONCENTRADO > C.hhi([500, 500, 400, 300, 300])


def test_el_ranking_ordena_por_ganancia_esperada_ponderada_y_el_dolar_la_mueve():
    seg = {"id": "S1", **{k: LIENZO[k] for k in ("comparten", "grupo", "quiere", "problema")}, "personas_del_grupo": 4,
           "productos": [producto(), producto(id="S1.P2", busqueda_ml="caro")]}
    ml = {**REPARTIDO, "caro": pubs(500, 500, 400, 300, 300, precio=160000, de="b")}
    ofertas = {**OFERTAS, "caro": OFERTAS["guia angulo"]}
    c = C.converger({"particion": "x", "segmentos": [seg]}, ml, ofertas, CAMBIO, JUICIOS)
    assert [h["id"] for h in c["ranking"]] == ["S1.P2", "S1.P1"]            # mismo costo, más precio: más ganancia esperada
    o = converge()["evidencia"]["oportunidad"]
    assert 0 <= o["probabilidad_de_superar_el_piso"] <= 1 and o["puntaje"] <= o["ganancia_esperada_del_lote_ars"]
    dolar_caro = converge(cambio={"cny_por_usd": 7.0, "ars_por_usd": 4000.0})
    assert dolar_caro["evidencia"]["oportunidad"]["ganancia_esperada_del_lote_ars"] < o["ganancia_esperada_del_lote_ars"]
    assert "$" in c["ranking"][0]["hipotesis"] and "¥" not in c["ranking"][0]["hipotesis"]


def test_solo_cuentan_las_publicaciones_que_compiten_con_lo_propuesto_y_su_precio_es_el_de_las_halladas_en_1688():
    # la búsqueda trae 5 publicaciones; solo p3 y p4 son lo propuesto: los líderes, la foto y el precio salen de ellas
    ml = {"guia angulo": {"publicaciones": [{**x, "precio": 90000 if x["titulo"] in ("p3", "p4") else 20000} for x in REPARTIDO["guia angulo"]["publicaciones"]]}}
    foto3 = "https://http2.mlstatic.com/D_NQ_NP_2X_3-F.jpg"
    assert converge(ml=ml, compiten=["p3", "p4"])["motivo"] == "falta buscarlo por imagen en 1688"          # la foto buscada era la de p0
    ofertas = {"guia angulo": {"fuente": "imagen", "imagenes": [foto3], "ofertas": [{**OFERTAS["guia angulo"]["ofertas"][0], "imagen_ml": foto3}]}}
    r = converge(ml=ml, ofertas=ofertas, juicios={foto3: JUICIOS[FOTO]}, compiten=["p3", "p4"])
    assert r["estado"] == "hipótesis" and r["evidencia"]["mercado_libre"]["precio_de_las_halladas"] == 90000
    assert r["evidencia"]["mercado_libre"]["lideres"] == 2 and r["evidencia"]["oportunidad"]["lote"] == 300
    assert converge(ml=ml, compiten=[])["motivo"].startswith("nadie vende lo propuesto")


def test_la_marca_no_da_precio_de_referencia_y_el_pack_se_lleva_a_lo_que_vende_mercado_libre():
    # p0 (el que más vendió) es Bosch: la foto y el precio salen de p1, el primer genérico
    foto1 = "https://http2.mlstatic.com/D_NQ_NP_2X_1-F.jpg"
    compiten = {"p0": "Bosch", "p1": None, "p2": None, "p3": None, "p4": None}
    ml = {"guia angulo": {"publicaciones": [{**x, "precio": 300000 if x["titulo"] == "p0" else 80000} for x in REPARTIDO["guia angulo"]["publicaciones"]]}}
    assert converge(ml=ml, compiten=compiten)["motivo"] == "falta buscarlo por imagen en 1688"
    ofertas = {"guia angulo": {"fuente": "imagen", "imagenes": [foto1], "ofertas": [{**OFERTAS["guia angulo"]["ofertas"][0], "imagen_ml": foto1}]}}
    r = converge(ml=ml, ofertas=ofertas, juicios={foto1: JUICIOS[FOTO]}, compiten=compiten)
    assert r["evidencia"]["mercado_libre"]["precio_de_las_halladas"] == 80000
    assert "compite con marcas reconocidas (Bosch)" in r["evidencia"]["oportunidad"]["riesgos"]
    assert converge(ml=ml, compiten={"p0": "Bosch"})["motivo"].startswith("los líderes que compiten son todos de marca")
    # Mercado Libre vende el pack de 10 y 1688 la unidad: el costo de lo que se vende es 10 veces el de la unidad
    pack = {FOTO: {"unidades_ml": 10, "ofertas": {"1": {"veredicto": "mismo", "variante": 1, "unidades": 1}, "2": {"veredicto": "otro"}}}}
    assert converge(juicios=pack)["evidencia"]["proveedor_1688"]["fob_usd"][1] == round(10 * 32 / 7, 2)


def test_proveedores_sin_nada_pendiente_no_busca_ni_guarda_una_captura_vacia(monkeypatch, tmp_path):
    from harness import proveedores as P
    monkeypatch.setattr(P, "pendientes", lambda particion: {})
    monkeypatch.setattr(P, "RAIZ", tmp_path)
    monkeypatch.setattr(P, "buscar", lambda *a, **k: pytest.fail("no debería llamar a Apify"))
    (tmp_path / "data/capturas").mkdir(parents=True)
    assert P.capturar("escala_dev_x") == {} and not list((tmp_path / "data/capturas").iterdir())
