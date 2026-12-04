"""Lo que tienen que cumplir la lectura de personas, el agrupado, el costo puesto y el cliente del modelo."""

import json
from types import SimpleNamespace

import pytest

from harness import costo_puesto as U
from harness.costo_puesto import EMBALAJE, LOGISTICA_M3, costo_puesto_usd, ingreso_neto_ars, margen
from harness.modelo import costo
from harness.personas import cruza_busquedas, errores_de_tarjeta, mapa_de_empatia, tarjetas_de_una_tanda, texto_del_segmento
from harness.voces import textos_con_id

TEXTOS = {"o1": "Muy bueno pero no trae el repuesto", "o2": "Excelente", "p1": "Venden los discos de repuesto? || No los tenemos",
          "p2": "Donde consigo repuesto del disco?", "p3": "Hacen envíos?"}
AFILADOR = {"id": "PX", "titulo": "Afilador", "vendidos": 1000, "precio": 50000, "busqueda": "afilador",
            "opiniones": [TEXTOS["o1"], TEXTOS["o2"]],
            "preguntas": [["Venden los discos de repuesto?", "No los tenemos"], ["Donde consigo repuesto del disco?", ""]]}


# --- Guardrail ---------------------------------------------------------------------------



# --- C1 y C2 -----------------------------------------------------------------------------



# --- C4 ----------------------------------------------------------------------------------









# --- C5: lo que la gente deja pasar ----------------------------------------------------





# --- C6 y costo puesto -------------------------------------------------------------------

def test_el_fob_maximo_deja_justo_el_margen_minimo():
    fob = {"fob": [2.0, 3.3, 7.0], "die": [0.18, 0.35], "volumen_m3": 0.00015}
    m = margen(fob, 17416, 1570)
    costo_ars = costo_puesto_usd(m["fob_maximo_usd"], 0.18, 0.00015, m["lote"])["total"] * 1570
    assert abs((ingreso_neto_ars(17416, m["envio_ars"]) - costo_ars) / 17416 - U.MIN_MARGEN_NETO) < 0.002


def test_la_logistica_cobra_al_menos_1_m3_por_embarque():
    lleno = costo_puesto_usd(5.0, 0.18, 0.001)
    chico = costo_puesto_usd(5.0, 0.18, 0.001, unidades_lote=100)  # 0,115 m3 -> se cobra 1 m3
    assert abs(lleno["logistica"] - LOGISTICA_M3 * 0.001 * EMBALAJE) < 0.01
    assert abs(chico["logistica"] - LOGISTICA_M3 / 100) < 0.01
    assert chico["total"] > lleno["total"]


# --- La divergencia (personas, segmentos, propuestas) ---------------------------------------

class LLMQueCorrige:
    """Paso A: primero inventa una cita; cuando el guardrail se la devuelve, la corrige."""
    def __init__(self, fragmentos=("inventado", "no trae el repuesto")):
        self.llamadas, self.fragmentos, self.messages = 0, fragmentos, self

    def create(self, **kw):
        frag = self.fragmentos[min(self.llamadas, len(self.fragmentos) - 1)]
        self.llamadas += 1
        d = {"personas": [{"texto": "o1", "dolor": "no consigue repuesto", "fragmento": frag},
                          {"texto": "p1", "teme": "quedarse sin discos", "fragmento": "discos de repuesto"}]}
        return SimpleNamespace(content=[SimpleNamespace(text=json.dumps(d))], usage=SimpleNamespace(input_tokens=1000, output_tokens=200))


def test_paso_a_el_llm_recibe_los_errores_del_guardrail_y_corrige():
    llm, traza = LLMQueCorrige(), []
    tarjetas = tarjetas_de_una_tanda(llm, AFILADOR, textos_con_id(AFILADOR), traza)
    assert llm.llamadas == 2 and traza[0]["errores"] and not traza[1]["errores"]
    assert {t["id"] for t in tarjetas} == {"PX.o1", "PX.p1"} and tarjetas[0]["eligio"] and not tarjetas[1]["eligio"]


def test_paso_a_si_el_llm_insiste_con_una_cita_falsa_esa_persona_no_se_anota():
    llm, traza = LLMQueCorrige(fragmentos=("inventado",)), []
    tarjetas = tarjetas_de_una_tanda(llm, AFILADOR, textos_con_id(AFILADOR), traza)
    assert llm.llamadas == 2 and [t["id"] for t in tarjetas] == ["PX.p1"]
    assert errores_de_tarjeta({"texto": "o2", "fragmento": "Excelente"}, TEXTOS)   # no anota nada de la persona


def persona(pid, texto, **campos):
    vacios = dict.fromkeys(("situacion", "quiere_lograr", "dolor", "ganancia", "teme", "compara_con"), "")
    return {**vacios, **campos, "id": f"{pid}.{texto}", "producto": pid, "texto": texto, "fragmento": TEXTOS[texto],
            "eligio": texto.startswith("o")}


MIEMBROS = {t["id"]: t for t in [persona("PX", "o1", dolor="sin repuesto"), persona("PX", "p1", teme="sin discos"),
                                  persona("PY", "o1", situacion="taller chico"), persona("PY", "p2")]}






def test_el_mapa_de_empatia_lee_primero_a_quien_le_duele_o_teme_algo():
    todos = {"PX": AFILADOR, "PY": {**AFILADOR, "id": "PY", "busqueda": "afilador"}}
    seg = {"id": "S1", "tipicos": []}
    m = mapa_de_empatia(seg, list(MIEMBROS.values()), todos, {})
    ids = [v["id"] for v in m["voces"]]
    assert m["personas"] == 4 and m["compraron"] == 2 and m["dudan"] == 2 and set(m["productos"]) == {"PX", "PY"}
    assert m["les_sale_mal"] == 2 and ids[0] == "PX.o1" and ids.index("PX.p1") < ids.index("PY.p2")


def test_se_agrupa_por_quien_es_que_quiere_y_que_le_pasa_sin_el_producto_ni_la_ganancia():
    t = {"situacion": "taller chico", "quiere_lograr": "afilar rápido", "dolor": "pierde el ángulo", "teme": "",
         "ganancia": "quedó conforme", "compara_con": "la piedra", "producto": "PX"}
    assert texto_del_segmento(t) == "quién es: taller chico. qué quiere lograr: afilar rápido. qué le duele: pierde el ángulo"






def test_los_grupos_cruzan_busquedas_solo_con_dos_personas_en_cada_una():
    assert cruza_busquedas(["a", "a", "b", "b"]) and not cruza_busquedas(["a", "a", "a", "b"])


def test_costo_del_llm_por_tokens():
    from harness.modelo import USD_POR_MILLON_DE_TOKENS as P
    r = costo([{"tokens": {"entrada": 1_000_000, "salida": 200_000}, "segundos": 2.0}])
    assert r["usd"] == round(P["entrada"] + 0.2 * P["salida"], 4) and r["segundos"] == 2.0


def test_costo_de_claude_usa_el_precio_de_su_modelo():
    from harness.modelo import PRECIOS
    traza = [{"tokens": {"entrada": 1_000_000, "salida": 200_000}, "segundos": 1.0}]
    p = PRECIOS["claude-opus-5-5"]
    assert costo(traza, "claude-opus-5-5")["usd"] == round(p["entrada"] + 0.2 * p["salida"], 4)
    assert costo(traza)["usd"] != costo(traza, "claude-opus-5-5")["usd"]   # sin modelo, sigue siendo DeepSeek


class _ClaudeFalso:
    """Imita al SDK de Anthropic: razonamiento antes del texto, y guarda con qué se lo llamó."""
    def __init__(self, stop_reason="end_turn", texto='{"ok": 1}'):
        self.llamadas, self.messages = [], self
        self._r = SimpleNamespace(
            content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=texto)],
            stop_reason=stop_reason, usage=SimpleNamespace(input_tokens=11, output_tokens=7))

    def stream(self, **pedido):
        self.llamadas.append(pedido)
        r = self._r
        class Flujo:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def get_final_message(self): return r
        return Flujo()


def test_claude_devuelve_la_misma_forma_que_deepseek_y_baja_el_esfuerzo_en_vez_de_apagar_el_razonamiento():
    from harness.modelo import Claude
    api = _ClaudeFalso()
    c = Claude("claude-haiku-5-5", api=api)
    r = c.messages.create(model="otro", max_tokens=100, messages=[{"role": "user", "content": "x"}], pensar=False)
    assert r.content[0].text == '{"ok": 1}' and r.usage.input_tokens == 11 and r.usage.output_tokens == 7
    assert api.llamadas[0]["model"] == "claude-haiku-5-5" and api.llamadas[0]["output_config"] == {"effort": "low"}
    assert "thinking" not in api.llamadas[0] and "temperature" not in api.llamadas[0]
    c.messages.create(model="x", max_tokens=100, messages=[], pensar=True)
    assert api.llamadas[1]["output_config"] == {"effort": "high"}


def test_con_reintento_usa_el_modelo_del_cliente_y_se_detiene_si_claude_corta_o_se_niega():
    from harness.modelo import Claude, RespuestaCortada, RespuestaRechazada, con_reintento
    traza = []
    api = _ClaudeFalso()
    assert con_reintento(Claude("claude-opus-5-5", api=api), "p", lambda s: [], traza, "paso") == {"ok": 1}
    assert api.llamadas[0]["model"] == "claude-opus-5-5" and traza[0]["tokens"] == {"entrada": 11, "salida": 7}
    with pytest.raises(RespuestaCortada):
        con_reintento(Claude("claude-opus-5-5", api=_ClaudeFalso("max_tokens")), "p", lambda s: [], [], "paso")
    with pytest.raises(RespuestaRechazada):
        con_reintento(Claude("claude-opus-5-5", api=_ClaudeFalso("refusal", "")), "p", lambda s: [], [], "paso")






def test_costos_de_dos_modelos_se_suman_cada_uno_a_su_precio():
    from harness.modelo import MODELO, PRECIOS, costos
    t = [{"tokens": {"entrada": 1_000_000, "salida": 0}, "segundos": 1.0}]
    assert costos({MODELO: t}) == costo(t)       # con un solo modelo, igual que siempre
    r = costos({MODELO: t, "claude-sonnet-5-5": t})
    assert r["usd"] == round(PRECIOS[MODELO]["entrada"] + PRECIOS["claude-sonnet-5-5"]["entrada"], 4)
    assert set(r["por_modelo"]) == {MODELO, "claude-sonnet-5-5"} and r["segundos"] == 2.0


def test_quien_juzga_es_el_mismo_cliente_salvo_que_se_pida_otro_modelo(monkeypatch):
    pytest.importorskip("anthropic")
    from harness.modelo import clientes
    monkeypatch.setenv("DEEPSEEK_API_KEY", "x")
    monkeypatch.delenv("MODELO_LLM", raising=False)
    monkeypatch.delenv("MODELO_JUEZ", raising=False)
    propone, juzga = clientes()
    assert propone is juzga and propone.modelo == "deepseek-flash"
    monkeypatch.setenv("MODELO_JUEZ", "deepseek-flash")
    propone, juzga = clientes()
    assert propone is juzga                          # mismo modelo: un solo cliente, una sola traza
    monkeypatch.setenv("MODELO_JUEZ", "claude-sonnet-5-5")
    propone, juzga = clientes()
    assert propone.modelo == "deepseek-flash" and juzga.modelo == "claude-sonnet-5-5"










def test_claude_rechaza_un_modelo_sin_precio():
    from harness.modelo import Claude
    with pytest.raises(ValueError):
        Claude("claude-inventado", api=object())


# --- De punta a punta --------------------------------------------------------------------



def test_semillas_atadas_al_prerregistro_y_distintas():
    import subprocess
    from harness import semillas as S
    plan = subprocess.run(["git", "show", f"{S.PLAN}:data/evaluacion/test2/PRERREGISTRO.md"], cwd=S.PRERREGISTRO.parents[3],
                          capture_output=True, text=True, encoding="utf-8")
    if plan.returncode:
        pytest.skip("sin historial de git: no se puede leer el plan tal como quedó antes de correr")
    assert S.madre_del_prerregistro(plan.stdout) == S.SEMILLA_MADRE  # la madre sale del plan escrito antes de correr
    todas = {S.semilla(b, c) for b in ("programa", "de_una") for c in range(1, 12)}
    assert len(todas) == 22                                        # una distinta por brazo y corrida
    assert S.semilla("de_una", 3) == S.semilla("de_una", 3)        # reproducible
