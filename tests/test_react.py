"""El agente ReAct: el código corta los topes, rechaza lo que no se puede medir y lo que entrega lo leen los
filtros sin cambios. El modelo es falso: sigue un guion de llamadas, sin red ni claves."""

import json
from types import SimpleNamespace

import pytest

from harness import converger as C
from harness import react as R

CAMBIO = {"cny_por_usd": 7.2, "ars_por_usd": 1645}
ML = {"guia angulo": {"publicaciones": [{"titulo": f"guía {n}", "url": f"u{n}", "precio": 30000, "vendidos": v, "internacional": 0,
                                         "imagen": f"https://http2.mlstatic.com/D_NQ_NP_2X_{n}-F.jpg"} for n, v in enumerate((5000, 4000, 3000))]}}
PRODUCTOS = {"PX": {"busqueda": "guia angulo", "titulo": "Guía", "precio": 30000, "vendidos": 500,
                    "opiniones": ["No sirve para cuchillos chicos, se resbala todo el tiempo y pierdo el ángulo"], "preguntas": ["¿Sirve para tijeras?"]}}
BUENA = {"grupo": "quienes afilan en casa", "quiere": "afilar sin perder el ángulo", "problema": "la guía se resbala",
         "producto": "guía de afilado con base antideslizante", "como": "fija el ángulo", "busqueda_ml": "guia angulo",
         "busqueda_1688": "磨刀角度器", "largo_cm": 10, "ancho_cm": 5, "alto_cm": 3, "regimen": "libre"}
FILA_1688 = {"offerId": 1, "title": "磨刀器", "priceMin": 3.5, "minOrderQuantity": 2, "searchImageUrl": "x"}


class Falso:
    """Devuelve, vuelta a vuelta, las llamadas del guion (una lista de (herramienta, argumentos) por vuelta)."""
    modelo = "deepseek-flash"

    def __init__(self, guion, tokens=1000):
        self.guion, self.tokens, self.vistos = list(guion), tokens, []
        self.messages = self

    def create(self, model, max_tokens, messages, pensar=True, herramientas=None):
        self.vistos.append(list(messages))
        llamadas = [SimpleNamespace(id=f"c{len(self.vistos)}.{i}", nombre=n, argumentos=a if isinstance(a, str) else json.dumps(a))
                    for i, (n, a) in enumerate(self.guion.pop(0) if self.guion else [])]
        return SimpleNamespace(content=[SimpleNamespace(text="")], stop_reason="tool_calls" if llamadas else "stop", llamadas=llamadas,
                               mensaje={"role": "assistant", "content": ""}, usage=SimpleNamespace(input_tokens=self.tokens, output_tokens=10))


@pytest.fixture
def h(monkeypatch):
    monkeypatch.setattr(R, "productos", lambda particion: PRODUCTOS)
    buscadas = []
    herramientas = R.Herramientas("escala_dev", ML, CAMBIO, buscar=lambda fotos: buscadas.append(fotos) or [FILA_1688])
    herramientas.buscadas = buscadas
    return herramientas


def test_el_agente_entrega_y_lo_que_entrega_lo_leen_los_filtros_sin_cambios(h):
    guion = [[("listar_busquedas", {})], [("leer_voces", {"producto": "PX"}), ("ver_busqueda_ml", {"busqueda": "guia angulo"})],
             [("entregar", {"hipotesis": [BUENA]})]]
    salida = R.react(Falso(guion), "escala_dev", h)
    assert salida["termino"] == "entregó" and salida["vueltas"] == 3 and salida["hipotesis_entregadas"] == 1
    assert [t["herramienta"] for t in salida["trayectoria"]] == ["listar_busquedas", "leer_voces", "ver_busqueda_ml", "entregar"]
    assert "PX.o1" in salida["trayectoria"][1]["resultado"]                    # las voces crudas, con id para citar
    fila = C.converger(salida, ML, {}, CAMBIO)["grupos"][0]["productos"][0]
    assert (fila["id"], fila["estado"], fila["en"]) == ("R001.P1", "falta dato", "4 proveedor")   # pasa demanda y saturación; falta 1688


def test_el_verificador_rechaza_lo_que_no_se_puede_medir_y_el_agente_tiene_otra_vuelta(h):
    sin_chino = {**BUENA, "busqueda_1688": "knife guide"}
    sin_medidas = {**BUENA, "alto_cm": 0}
    incompleta = {k: v for k, v in BUENA.items() if k != "busqueda_ml"}
    for mala in (sin_chino, sin_medidas, incompleta, {**BUENA, "regimen": "quizás"}):
        assert R.errores_de_entrega([mala])
    assert R.errores_de_entrega([BUENA]) == [] and R.errores_de_entrega([]) == []     # entregar nada es una respuesta válida
    otra = {**BUENA, "producto": "otra guía", "busqueda_ml": "Guia  Angulo"}           # la misma búsqueda, escrita distinto
    assert any("repite la búsqueda" in e for e in R.errores_de_entrega([BUENA, otra]))
    assert R.errores_de_entrega([BUENA, {**otra, "busqueda_ml": "afilador manual"}]) == []
    guion = [[("entregar", {"hipotesis": [sin_chino]})], [("entregar", {"hipotesis": [BUENA]})]]
    salida = R.react(Falso(guion), "escala_dev", h)
    assert salida["trayectoria"][0]["error"] and "chino" in salida["trayectoria"][0]["resultado"]
    assert salida["termino"] == "entregó" and salida["hipotesis_entregadas"] == 1


def test_una_llamada_mal_hecha_vuelve_como_error_y_no_corta_la_corrida(h):
    malas = [("no_existe", {}), ("leer_voces", "{no es json"), ("leer_voces", {"producto": "ZZ"}), ("leer_voces", {}),
             ("ver_busqueda_ml", {"busqueda": "sin capturar"}), ("leer_skill", {"nombre": "mismo_producto"}),   # un skill de juez: no
             ("calcular_margen", {"precio_ml_ars": 30000, "fob_usd": 1}), ("buscar_1688", {"busqueda": "sin capturar"})]
    salida = R.react(Falso([malas, [("entregar", {"hipotesis": []})]]), "escala_dev", h)
    assert [t["error"] for t in salida["trayectoria"]] == [True] * len(malas) + [False]
    assert salida["termino"] == "entregó" and salida["segmentos"] == []


def test_al_llegar_al_tope_de_vueltas_se_le_pide_entregar_y_si_no_entrega_queda_en_cero(h, monkeypatch):
    monkeypatch.setattr(R, "MAX_VUELTAS", 3)
    falso = Falso([[("tipo_de_cambio", {})]] * 20)                               # nunca entrega
    salida = R.react(falso, "escala_dev", h)
    assert salida["termino"] == "tope sin entregar" and salida["hipotesis_entregadas"] == 0
    assert salida["vueltas"] == 3 + R.VUELTAS_PARA_ENTREGAR                     # no sigue gastando
    assert any("presupuesto" in str(m.get("content")) for m in falso.vistos[-1])
    obediente = Falso([[("tipo_de_cambio", {})]] * 3 + [[("entregar", {"hipotesis": [BUENA]})]])
    assert R.react(obediente, "escala_dev", h)["termino"] == "entregó"           # avisado, entrega lo que tiene


def test_el_tope_de_gasto_corta_antes_que_el_de_vueltas(h, monkeypatch):
    monkeypatch.setattr(R, "MAX_USD_LLM", 0.01)                                 # 40.000 tokens de entrada a USD 0,30 el millón
    salida = R.react(Falso([[("tipo_de_cambio", {})]] * 20, tokens=40000), "escala_dev", h)
    assert salida["vueltas"] == 1 + R.VUELTAS_PARA_ENTREGAR and salida["termino"] == "tope sin entregar"


def test_1688_cuesta_fotos_y_no_se_paga_dos_veces_la_misma_busqueda(h, monkeypatch):
    primera, _ = h.despachar("buscar_1688", json.dumps({"busqueda": "guia angulo"}))
    h.despachar("buscar_1688", json.dumps({"busqueda": "guia angulo"}))
    assert len(h.buscadas) == 1 and h.fotos_usadas == C.FOTOS_POR_PRODUCTO
    assert json.loads(primera)[0]["precio_cny"] == 3.5 and "parecido" not in primera     # trae precios, no un juicio
    monkeypatch.setattr(R, "MAX_FOTOS_1688", C.FOTOS_POR_PRODUCTO)
    h.en_1688.clear()
    resultado, error = h.despachar("buscar_1688", json.dumps({"busqueda": "guia angulo"}))
    assert error and "fotos" in resultado and len(h.buscadas) == 1


def test_ve_las_resenas_capturadas_y_tiene_las_mismas_tools_de_afuera_que_el_workflow(monkeypatch):
    monkeypatch.setattr(R, "productos", lambda particion: PRODUCTOS)
    h = R.Herramientas("escala_dev", ML, CAMBIO, buscar=lambda fotos: [], resenas={"u0": 820})
    vistas = json.loads(h.despachar("ver_busqueda_ml", json.dumps({"busqueda": "guia angulo"}))[0])
    assert [v["resenas"] for v in vistas] == [820, None, None]                 # la que no se capturó no se inventa
    assert {e["function"]["name"] for e in R.ESQUEMAS} == {"leer_skill", "listar_busquedas", "leer_voces", "ver_busqueda_ml",
                                                           "buscar_1688", "tipo_de_cambio", "entregar"}   # el margen lo calculan los filtros


def test_avisa_que_busquedas_tienen_foto_y_sin_foto_no_gasta_en_1688(monkeypatch):
    sin_foto = {"publicaciones": [{**x, "imagen": None} for x in ML["guia angulo"]["publicaciones"]]}
    monkeypatch.setattr(R, "productos", lambda particion: {**PRODUCTOS, "PY": {**PRODUCTOS["PX"], "busqueda": "sin foto"}})
    buscadas = []
    h = R.Herramientas("escala_dev", {**ML, "sin foto": sin_foto}, CAMBIO, buscar=lambda fotos: buscadas.append(fotos) or [])
    lista = {b["busqueda"]: b["con_foto"] for b in json.loads(h.despachar("listar_busquedas", "{}")[0])}
    assert lista == {"guia angulo": True, "sin foto": False}
    resultado, error = h.despachar("buscar_1688", json.dumps({"busqueda": "sin foto"}))
    assert error and "después" in resultado and buscadas == [] and h.fotos_usadas == 0


def test_las_instrucciones_son_las_del_one_shot_con_las_herramientas_en_lugar_de_los_datos():
    texto, one_shot = R.instrucciones(), R.PROMPT_ONE_SHOT.read_text(encoding="utf-8")
    for etiqueta in ("objetivo", "proceso"):
        assert R.bloque(one_shot, etiqueta) in texto
    assert "<datos>" not in texto and "listar_busquedas" in texto and "`entregar`" in texto
    assert "No tenés datos de 1688" not in texto


def test_test_no_se_corre_sin_prerregistro(monkeypatch, tmp_path):
    monkeypatch.setattr(R, "PRERREGISTRO_DE_TEST", tmp_path / "PRERREGISTRO.md")      # aunque ya exista el de verdad
    monkeypatch.setattr("sys.argv", ["react", "escala_test"])
    with pytest.raises(SystemExit, match="prerregistro"):
        R.main()


def test_el_cliente_de_deepseek_manda_las_herramientas_sin_forzar_json_y_lee_las_llamadas(monkeypatch):
    from harness import modelo as M
    enviados = []
    respuesta = {"choices": [{"finish_reason": "tool_calls", "message": {"role": "assistant", "content": "", "reasoning_content": "pienso",
                 "tool_calls": [{"id": "t1", "type": "function", "function": {"name": "leer_voces", "arguments": "{\"producto\": \"PX\"}"}}]}}],
                 "usage": {"prompt_tokens": 100, "completion_tokens": 5, "prompt_cache_hit_tokens": 60}}

    class Abierto:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps(respuesta).encode()
    monkeypatch.setattr(M.urllib.request, "urlopen", lambda pedido, timeout: enviados.append(json.loads(pedido.data)) or Abierto())
    r = M.DeepSeek("clave").create(model=M.MODELO, max_tokens=10, messages=[], herramientas=R.ESQUEMAS)
    assert enviados[0]["tools"] == R.ESQUEMAS and "response_format" not in enviados[0]
    assert (r.llamadas[0].nombre, r.llamadas[0].argumentos) == ("leer_voces", "{\"producto\": \"PX\"}")
    assert r.mensaje["reasoning_content"] == "pienso" and r.usage.cache_tokens == 60     # el razonamiento vuelve entero al historial
    M.DeepSeek("clave").create(model=M.MODELO, max_tokens=10, messages=[])
    assert enviados[1]["response_format"] == {"type": "json_object"} and "tools" not in enviados[1]   # sin herramientas, como siempre


def test_el_contexto_lleno_tambien_pide_entregar(h, monkeypatch):
    monkeypatch.setattr(R, "MAX_TOKENS_DE_CONTEXTO", 5000)
    salida = R.react(Falso([[("tipo_de_cambio", {})]] * 20, tokens=6000), "escala_dev", h)    # 6.000 tokens de entrada ya en la primera vuelta
    assert salida["vueltas"] == 1 + R.VUELTAS_PARA_ENTREGAR and salida["termino"] == "tope sin entregar"


def test_si_la_api_se_cae_a_mitad_queda_lo_que_hizo_y_lo_que_gasto(h):
    class SeCae(Falso):
        def create(self, *a, **k):
            if len(self.vistos) == 1:                 # la segunda llamada falla
                raise ConnectionError("la API no responde")
            return super().create(*a, **k)
    salida = R.react(SeCae([[("listar_busquedas", {})], [("entregar", {"hipotesis": [BUENA]})]]), "escala_dev", h)
    assert salida["termino"].startswith("error: ConnectionError") and salida["hipotesis_entregadas"] == 0
    assert salida["vueltas"] == 1 and salida["costo"]["tokens_entrada"] == 1000     # la vuelta cobrada queda contada
    assert [t["herramienta"] for t in salida["trayectoria"]] == ["listar_busquedas"]
