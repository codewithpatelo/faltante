"""La parte divergente: de lo que la gente dice y hace a los productos que resolverían su problema.

    A  tarjetas (harness/personas.py)           el mapa de empatía de cada persona: qué quiere lograr, qué le
                                                duele, qué valora, qué teme (votos con las manos).
    S  grupos   (harness/personas.py, código)   personas parecidas por lo que quieren y les pasa, de búsquedas distintas.
    L  lienzo   (skills/armar_lienzo)           por grupo: el enunciado «grupo identificable que quiere ... pero ...»
                                                y el perfil del cliente del lienzo de propuesta de valor (jobs, pains,
                                                gains; Osterwalder et al., 2014), citando personas; o lo descarta.
    P  productos (skills/proponer_productos)    el otro lado del lienzo: qué productos, de categorías distintas,
                                                alivian esos pains y crean esos gains, con su búsqueda en Mercado
                                                Libre y en 1688. Lee también qué elige y qué deja pasar el grupo
                                                (votos con los pies).
    R  restricciones (skills/chequear_restricciones)  otro llamado, que no sabe para quién son, dice si
                                                importarlos es libre, lleva trámite o está prohibido.

La parte convergente (harness/converger.py) prueba cada conjunto de productos con datos de Mercado
Libre y de 1688. Guarda en data/serendipia/emprender_<particion>.json y reusa lo ya hecho.

    DEEPSEEK_API_KEY=... python -m harness.emprender escala_dev
"""

from __future__ import annotations

import json
import re
import sys

from harness import semillas as S
from harness import personas as P
from harness.modelo import clientes, con_reintento, costos, en_paralelo
from harness.voces import RAIZ, productos

SKILL_L = RAIZ / "skills/armar_lienzo/SKILL.md"
SKILL_P = RAIZ / "skills/proponer_productos/SKILL.md"
SKILL_R = RAIZ / "skills/chequear_restricciones/SKILL.md"
VERSION = "lienzo_productos_restricciones_1"   # si cambia, se rehace lo guardado
PERSONAS_QUE_LEE = P.PERSONAS_EN_EL_MAPA       # las más típicas de cada grupo
MIN_PAINS, MIN_JOBS = 2, 1                     # un problema compartido tiene al menos dos dolores dichos y algo que se intenta hacer
MIN_PRODUCTOS, MAX_PRODUCTOS = 3, 6            # un conjunto de sustitutos, no una sola idea; más de 6 no se alcanzan a verificar
MIN_CATEGORIAS = 2                             # el problema se resuelve desde categorías distintas (si no, es mejorar un producto)
# De qué campos de la tarjeta puede salir cada parte del lienzo: un ítem solo lo puede citar quien lo dijo.
ORIGEN = {"jobs": ("quiere_lograr", "situacion"), "pains": ("dolor", "teme"), "gains": ("ganancia", "compara_con")}
REGIMENES = ("libre", "tramite", "prohibido")
CHINO = re.compile(r"[一-鿿]")


def linea(t: dict, todos: dict) -> str:
    return f"[{t['id']}] {todos[t['producto']]['busqueda']} | " + " | ".join(f"{c}: {t[c]}" for c in P.CAMPOS if t.get(c))


# --- L · El lienzo del grupo -----------------------------------------------------------------

def errores_de_lienzo(d: dict, miembros: set[str], tarjetas: dict, todos: dict) -> list[str]:
    if d.get("comparten") is False:
        return []
    errores = [f"falta {p}" for p in ("grupo", "quiere", "problema") if not str(d.get(p, "")).strip()]
    citadas = [i for i in dict.fromkeys(d.get("personas") or []) if i in miembros]
    if not P.cruza_busquedas([todos[tarjetas[i]["producto"]]["busqueda"] for i in citadas]):
        errores.append(f"`personas` tiene que citar al menos {P.MIN_PERSONAS_POR_BUSQUEDA} personas del grupo de cada una de "
                       f"al menos {P.MIN_BUSQUEDAS_POR_GRUPO} búsquedas distintas")
    lienzo = d.get("lienzo") or {}
    for parte, campos in ORIGEN.items():
        for n, item in enumerate(lienzo.get(parte) or []):
            quienes = item.get("personas") or []
            if not str(item.get("texto", "")).strip() or not quienes:
                errores.append(f"{parte}[{n}]: falta el texto o las personas")
            for i in quienes:
                if i not in miembros:
                    errores.append(f"{parte}[{n}] cita a alguien que no es del grupo: {i}")
                elif not any(tarjetas[i].get(c) for c in campos):
                    errores.append(f"{parte}[{n}] cita a {i}, que no tiene {' ni '.join(campos)} anotado")
    if len(lienzo.get("pains") or []) < MIN_PAINS or len(lienzo.get("jobs") or []) < MIN_JOBS:
        errores.append(f"el lienzo necesita al menos {MIN_PAINS} pains y {MIN_JOBS} job")
    return errores


def armar_lienzo(cliente, segmento: dict, tarjetas: dict, todos: dict, traza: list) -> dict:
    leidas = segmento["tipicos"][:PERSONAS_QUE_LEE]
    if S.corrida() > 1:                 # repeticiones: mismas personas, en otro orden (harness/semillas.py)
        leidas = S.azar("programa", segmento["id"]).sample(leidas, len(leidas))
    prompt = (f"{SKILL_L.read_text(encoding='utf-8')}\n\n---\n\nPERSONAS DEL GRUPO ({len(segmento['tipicos'])}; "
              f"estas son las {len(leidas)} más típicas)\n" + "\n".join(linea(tarjetas[i], todos) for i in leidas)
              + "\n\nRespondé SOLO con el JSON de la salida.")
    miembros = set(leidas)
    validar = lambda d: {"lienzo": e} if (e := errores_de_lienzo(d, miembros, tarjetas, todos)) else {}
    d = con_reintento(cliente, prompt, validar, traza, f"L {segmento['id']}")
    if d.get("comparten") is False:
        return {"comparten": False, "razon": d.get("razon", "")}
    d = sin_citas_invalidas(d, miembros, tarjetas)
    if e := errores_de_lienzo(d, miembros, tarjetas, todos):
        return {"comparten": False, "razon": "no pasó el guardrail: " + "; ".join(e[:3])}
    return {"comparten": True, **{k: d[k] for k in ("grupo", "quiere", "problema")},
            "personas": list(dict.fromkeys(d["personas"])), "lienzo": {p: d["lienzo"].get(p) or [] for p in ORIGEN}}


def sin_citas_invalidas(d: dict, miembros: set[str], tarjetas: dict) -> dict:
    """Si después del reintento queda una cita que no vale (alguien de afuera, o que no dijo eso), se saca la
    cita; un ítem que se queda sin nadie que lo diga se saca entero. Lo que queda se vuelve a chequear."""
    lienzo = {}
    for parte, campos in ORIGEN.items():
        lienzo[parte] = []
        for item in (d.get("lienzo") or {}).get(parte) or []:
            quienes = [i for i in dict.fromkeys(item.get("personas") or []) if i in miembros and any(tarjetas[i].get(c) for c in campos)]
            if quienes and str(item.get("texto", "")).strip():
                lienzo[parte].append({"texto": item["texto"], "personas": quienes})
    return {**d, "personas": [i for i in dict.fromkeys(d.get("personas") or []) if i in miembros], "lienzo": lienzo}


def enunciado(s: dict) -> str:
    return f"{s['grupo']} que quiere {s['quiere']} pero {s['problema']}"


# --- P · Los productos que lo resuelven --------------------------------------------------------

def errores_de_productos(d: dict, lienzo: dict) -> list[str]:
    ps = d.get("productos") or []
    errores = []
    if not MIN_PRODUCTOS <= len(ps) <= MAX_PRODUCTOS:
        errores.append(f"tienen que ser de {MIN_PRODUCTOS} a {MAX_PRODUCTOS} productos")
    if len({str(p.get("categoria", "")).strip().lower() for p in ps}) < MIN_CATEGORIAS:
        errores.append(f"tienen que ser de al menos {MIN_CATEGORIAS} categorías distintas")
    if len({str(p.get("busqueda_ml", "")).strip().lower() for p in ps}) < len(ps):
        errores.append("dos productos tienen la misma busqueda_ml")
    for n, p in enumerate(ps):
        if not all(str(p.get(c, "")).strip() for c in ("producto", "como", "busqueda_ml", "busqueda_1688")):
            errores.append(f"productos[{n}]: falta producto, como, busqueda_ml o busqueda_1688")
        if not CHINO.search(str(p.get("busqueda_1688", ""))):
            errores.append(f"productos[{n}]: busqueda_1688 tiene que estar en chino")
        alivia = p.get("alivia") or []
        if not alivia or any(not isinstance(i, int) or not 0 <= i < len(lienzo["pains"]) for i in alivia):
            errores.append(f"productos[{n}]: `alivia` tiene que nombrar al menos un pain del lienzo por su número")
        if not all(isinstance(p.get(c), (int, float)) and p[c] > 0 for c in ("largo_cm", "ancho_cm", "alto_cm")):
            errores.append(f"productos[{n}]: faltan las medidas en cm")
    return errores


def hoy_compran(segmento: dict, miembros: list[dict], todos: dict, capturas: dict) -> dict:
    """Votos con los pies del grupo: con qué lo intentan hoy y, en cada búsqueda, qué se elige y qué se deja pasar."""
    mapa = P.mapa_de_empatia(segmento, miembros, todos, capturas)
    return {"productos": mapa["productos"], "busquedas": mapa["busquedas"]}


def proponer_productos(cliente, segmento: dict, contexto: dict, traza: list) -> list[dict]:
    numerado = {p: [f"{n}. {i['texto']} ({len(i['personas'])} personas)" for n, i in enumerate(segmento["lienzo"][p])] for p in ORIGEN}
    entrada = {"grupo": segmento["grupo"], "quiere": segmento["quiere"], "problema": segmento["problema"],
               "lienzo": numerado, "hoy_compran": contexto}
    prompt = (f"{SKILL_P.read_text(encoding='utf-8')}\n\n---\n\nGRUPO\n{json.dumps(entrada, ensure_ascii=False, indent=1)}"
              "\n\nRespondé SOLO con el JSON de la salida.")
    validar = lambda d: {"productos": e} if (e := errores_de_productos(d, segmento["lienzo"])) else {}
    d = con_reintento(cliente, prompt, validar, traza, f"P {segmento['id']}")
    return [] if errores_de_productos(d, segmento["lienzo"]) else [{**p, "id": f"{segmento['id']}.P{n + 1}"} for n, p in enumerate(d["productos"])]


# --- R · Restricciones para importarlos --------------------------------------------------------

def chequear_restricciones(juez, prods: list[dict], traza: list, etiqueta: str) -> list[dict]:
    if not prods:
        return []
    lista = "\n".join(f"{n}. {p['producto']}: {p['como']}" for n, p in enumerate(prods))
    prompt = f"{SKILL_R.read_text(encoding='utf-8')}\n\n---\n\nPRODUCTOS\n{lista}\n\nRespondé SOLO con el JSON de la salida."

    def validar(d):
        por_i = {x.get("i"): x for x in d.get("productos") or []}
        malos = [n for n in range(len(prods)) if por_i.get(n, {}).get("regimen") not in REGIMENES
                 or (por_i[n]["regimen"] == "tramite" and not por_i[n].get("organismo"))]
        return {"productos": [f"falta o es inválido el producto {n}" for n in malos]} if malos else {}
    d = con_reintento(juez, prompt, validar, traza, f"R {etiqueta}", pensar=False)
    por_i = {x.get("i"): x for x in d.get("productos") or []}
    return [{k: por_i.get(n, {}).get(k) for k in ("regimen", "organismo", "por_que")} for n in range(len(prods))]


# --- Todo junto --------------------------------------------------------------------------------

def emprender(cliente, juez, particion: str, capturas: dict, previo: dict | None = None) -> dict:
    todos, traza, traza_juez = productos(), [], []
    gente = P.personas_guardadas(particion) or P.personas_de_la_particion(cliente, particion, traza)
    tarjetas = {t["id"]: t for t in gente["tarjetas"]}
    hechos = {s["id"]: s for s in (previo or {}).get("segmentos", [])} if (previo or {}).get("version") == VERSION else {}
    cruzan = [s for s in gente["segmentos"]
              if P.cruza_busquedas([todos[tarjetas[i]["producto"]]["busqueda"] for i in s["tipicos"]])]

    def uno(s):
        if s["id"] in hechos:
            return hechos[s["id"]]
        base = {"id": s["id"], "personas_del_grupo": len(s["tipicos"]),
                "busquedas": sorted({todos[tarjetas[i]["producto"]]["busqueda"] for i in s["tipicos"]})}
        lz = armar_lienzo(cliente, s, tarjetas, todos, traza)
        if not lz["comparten"]:
            return {**base, **lz}
        seg = {**base, **lz}
        prods = proponer_productos(cliente, seg, hoy_compran(s, [tarjetas[i] for i in s["tipicos"]], todos, capturas), traza)
        restr = chequear_restricciones(juez, prods, traza_juez, s["id"])
        return {**seg, "productos": [{**p, "restriccion": r} for p, r in zip(prods, restr)]}

    segmentos = en_paralelo(uno, cruzan)
    trazas = {cliente.modelo: traza} if juez is cliente else {cliente.modelo: traza, juez.modelo: traza_juez}
    if juez is cliente:
        traza += traza_juez
    return {"version": VERSION, "particion": particion, "corrida": S.corrida(), "semilla": S.semilla("programa", S.corrida()),
            "quien": cliente.modelo, "juez_de_restricciones": juez.modelo,
            "costo": costos(trazas), "personas": len(tarjetas), "grupos": len(gente["segmentos"]),
            "grupos_que_cruzan_busquedas": len(cruzan), "segmentos": segmentos}


# --- La salida de los brazos que entregan hipótesis ya armadas ------------------------------------

NECESARIOS = ("grupo", "quiere", "problema", "producto", "como", "busqueda_ml")


def al_formato_del_programa(hipotesis: list, prefijo: str = "U") -> list[dict]:
    """Las hipótesis de un brazo que entrega su resultado final (el One-Shot, data/evaluacion/test2/de_una.py, y
    el agente ReAct, harness/react.py) con la forma que lee harness/converger.py: un grupo por hipótesis, con un
    solo producto. La que no trae los campos NECESARIOS no se puede medir y cuenta como no entregada."""
    segmentos = []
    for n, h in enumerate(hipotesis, 1):
        if not isinstance(h, dict) or not all(str(h.get(c, "")).strip() for c in NECESARIOS):
            continue                                 # sin estos campos no se puede medir: cuenta como no entregada
        medidas = {c: h[c] if isinstance(h.get(c), (int, float)) and h[c] > 0 else 20 for c in ("largo_cm", "ancho_cm", "alto_cm")}
        regimen = h.get("regimen") if h.get("regimen") in REGIMENES else "libre"
        segmentos.append({"id": f"{prefijo}{n:03d}", "comparten": True, "personas_del_grupo": None, "grupo": h["grupo"], "quiere": h["quiere"],
                          "problema": h["problema"], "lienzo_del_modelo": h.get("lienzo"), "lo_que_estimo": {
                              k: h.get(k) for k in ("unidades_del_primer_lote", "precio_en_ml_ars", "costo_puesto_ars",
                                                    "ganancia_esperada_del_lote_ars", "riesgos", "hipotesis")},
                          "productos": [{"id": f"{prefijo}{n:03d}.P1", "producto": h["producto"], "como": h["como"], "busqueda_ml": h["busqueda_ml"],
                                         "busqueda_1688": h.get("busqueda_1688"), **medidas,
                                         "restriccion": {"regimen": regimen, "organismo": h.get("organismo"), "por_que": None}}]})
    return segmentos


if __name__ == "__main__":
    from harness.converger import capturas
    particion = sys.argv[1] if len(sys.argv) > 1 else "escala_dev"
    destino = RAIZ / f"data/serendipia/emprender_{particion}{S.sufijo()}.json"
    previo = json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else None
    cliente, juez = clientes()
    salida = emprender(cliente, juez, particion, capturas("captura_ml_*.json"), previo)
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    con = [s for s in salida["segmentos"] if s.get("comparten")]
    print(f"{destino.relative_to(RAIZ)}: {salida['costo']}, {salida['grupos_que_cruzan_busquedas']} grupos, "
          f"{len(con)} con lienzo, {sum(len(s.get('productos', [])) for s in con)} productos")

