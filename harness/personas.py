"""Perfilar a la gente y agruparla en segmentos: quiénes quieren resolver lo mismo y no pueden por
la misma traba, aunque hayan comprado cosas distintas.

    A  tarjetas  (skills/leer_personas)       el LLM lee las voces de cada producto y anota, por
                                               persona: situación, qué quiere lograr, dolor,
                                               ganancia, qué teme, con qué compara y una cita.
    S  grupos    (código, sin LLM)            las tarjetas de quienes tienen un dolor o un temor
                                               se agrupan por significado con lo que define un
                                               segmento (quién es, qué quiere, qué le duele, qué
                                               teme), sin el producto ni la ganancia: modelo de
                                               oraciones multilingüe y Ward (como Timoshenko y
                                               Hauser 2019 con las necesidades; BERTopic).
    N  segmento  (skills/nombrar_segmento)    el LLM lee cada grupo que cruza búsquedas y dice
                                               "[quiénes] que quieren resolver X, hacen Y, pero
                                               sufren Z", citando sus voces, o que no comparten un
                                               problema.
    T  traba     (skills/juzgar_traba)        otro llamado, que solo ve la frase, dice si la traba
                                               es del problema o de la compra online (foto, medida
                                               informada, envío): esa la resuelve el vendedor, no
                                               un producto importado, y el segmento se descarta.

Versiones anteriores (BITACORA.md): (1) el LLM definía los grupos por la "situación", que falta
en el 67% de las tarjetas, y salían por categoría; (2) un paso reescribía cada tarjeta como un
"trabajo" sin el producto y se agrupaban los trabajos: la revisión humana del 19/11 lo encontró
redundante y ruidoso. La exploración del 19/11 (rama explorar-segmentos) comparó que el LLM arme
la lista de segmentos (TnT-LLM) contra agrupar por parecido y que el LLM nombre o descarte: a
ciegas, 2 de 6 contra 3 de 4 (data/evaluacion/segmentos/).

Todo se guarda en data/serendipia/personas_<particion>_api.json y se reusa.
"""

from __future__ import annotations

import json
from collections import Counter

from harness.modelo import con_reintento, en_paralelo
from harness.voces import RAIZ, productos, sin_acentos, textos_con_id

SKILL_A = RAIZ / "skills/leer_personas/SKILL.md"
SKILL_N = RAIZ / "skills/nombrar_segmento/SKILL.md"
SKILL_T = RAIZ / "skills/juzgar_traba/SKILL.md"
MIN_PALABRAS_OPINION = 8          # decisión: "Excelente, llegó rápido" no cuenta nada de quien lo escribe; las preguntas se leen todas
VOCES_POR_LLAMADA = 50
MIN_PERSONAS_POR_BUSQUEDA = 2    # lo que el paso B necesita para proponer: 2 personas de cada una de 2 búsquedas
MIN_BUSQUEDAS_POR_GRUPO = 2       # el grupo cruza búsquedas: los 2 productos ancla de una misma búsqueda son la misma categoría
MODELO_DE_ORACIONES = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
PERSONAS_EN_EL_MAPA = 60          # las que leen los pasos N y B de cada grupo (primero aquellas a las que algo les sale mal).
                                  # El corte del árbol deja grupos de ese tamaño en promedio: más grandes, nadie lee a todos
                                  # sus miembros; más chicos, se parte gente que comparte el problema
CAMPOS_DEL_SEGMENTO = ("situacion", "quiere_lograr", "dolor", "teme")   # quién es, qué quiere y qué le pasa; la ganancia y
                                  # con qué compara hablan del producto
ALTERNATIVAS_QUE_VE = 4           # de cada búsqueda: las más elegidas y las que se dejaron pasar
CAMPOS = ("situacion", "quiere_lograr", "dolor", "ganancia", "teme", "compara_con")
AGRUPACION = "tarjetas_mpnet_ward_nombre_traba"      # versión de los segmentos guardados: si cambia, se recalculan


# --- A · Una tarjeta por persona -----------------------------------------------------------

def voces_a_leer(producto: dict) -> dict[str, str]:
    return {i: t for i, t in textos_con_id(producto).items()
            if i.startswith("p") or len(t.split()) >= MIN_PALABRAS_OPINION}


def errores_de_tarjeta(tarjeta: dict, voces: dict[str, str]) -> list[str]:
    """Guardrail: la persona existe y la cita está en su texto."""
    texto = voces.get(tarjeta.get("texto"))
    if texto is None:
        return [f"el texto {tarjeta.get('texto')} no está en esta tanda"]
    f = tarjeta.get("fragmento", "")
    if len(f) < 4 or sin_acentos(f) not in sin_acentos(texto):
        return [f"[{tarjeta['texto']}] el fragmento no está en el texto"]
    if not any(tarjeta.get(c) for c in CAMPOS):
        return [f"[{tarjeta['texto']}] no anota nada de la persona"]
    return []


def tarjetas_de_una_tanda(cliente, producto: dict, voces: dict[str, str], traza: list) -> list[dict]:
    lineas = "\n".join(f"[{i}] {t[:400]}" for i, t in voces.items())
    prompt = (f"{SKILL_A.read_text(encoding='utf-8')}\n\n---\n\nPRODUCTO: {producto['titulo']} | búsqueda: "
              f"{producto['busqueda']}\n\nTEXTOS\n{lineas}\n\nRespondé SOLO con el JSON de la salida.")
    validar = lambda d: {t.get("texto"): e for t in d.get("personas", []) if (e := errores_de_tarjeta(t, voces))}
    d = con_reintento(cliente, prompt, validar, traza, f"A {producto['id']}", pensar=False)
    return [{**{c: t.get(c, "") for c in CAMPOS}, "id": f"{producto['id']}.{t['texto']}", "producto": producto["id"],
             "texto": t["texto"], "fragmento": t["fragmento"], "eligio": t["texto"].startswith("o")}
            for t in d.get("personas", []) if not errores_de_tarjeta(t, voces)]


def tarjetas_de_la_particion(cliente, particion: str, traza: list, saltear: set = frozenset()) -> list[dict]:
    tandas = []
    for p in (p for pid, p in productos(particion).items() if pid not in saltear):
        voces = list(voces_a_leer(p).items())
        tandas += [(p, dict(voces[i:i + VOCES_POR_LLAMADA])) for i in range(0, len(voces), VOCES_POR_LLAMADA)]
    por_tanda = en_paralelo(lambda t: tarjetas_de_una_tanda(cliente, t[0], t[1], traza), tandas)
    vistas = {}
    for t in (t for tanda in por_tanda for t in tanda):
        vistas.setdefault(t["id"], t)         # una persona, una tarjeta
    return list(vistas.values())


def tarjetas_guardadas(particion: str) -> dict[str, dict]:
    """Las tarjetas ya leídas, por ID, sin llamar a la API (a diferencia de `personas_de_la_particion`, que
    vuelve a leer los productos que no dejaron ninguna tarjeta)."""
    archivo = RAIZ / f"data/serendipia/personas_{particion}_api.json"
    return {t["id"]: t for t in json.loads(archivo.read_text(encoding="utf-8"))["tarjetas"]}


# --- S · Grupos (código) ----------------------------------------------------------------------

def vectores(textos: list[str]):
    """Un vector por texto, normalizado, con un modelo de oraciones multilingüe. Corre en el
    workflow (requirements-llm.txt); los grupos quedan guardados y no hace falta para reproducir."""
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODELO_DE_ORACIONES).encode(textos, batch_size=64, normalize_embeddings=True)


def cruza_busquedas(busquedas_de_miembros: list[str]) -> bool:
    por_busqueda = Counter(busquedas_de_miembros)
    return sum(n >= MIN_PERSONAS_POR_BUSQUEDA for n in por_busqueda.values()) >= MIN_BUSQUEDAS_POR_GRUPO


def tiene_traba(t: dict) -> bool:
    return bool(t.get("dolor") or t.get("teme"))


def texto_del_segmento(t: dict) -> str:
    """Lo que define a qué segmento pertenece una persona, sin el producto."""
    nombres = {"situacion": "quién es", "quiere_lograr": "qué quiere lograr", "dolor": "qué le duele", "teme": "qué teme"}
    return ". ".join(f"{nombres[c]}: {t[c]}" for c in CAMPOS_DEL_SEGMENTO if t.get(c))


def agrupar(tarjetas: dict[str, dict]) -> tuple[list[dict], dict[str, str]]:
    """Ward sobre las tarjetas de quienes tienen un dolor o un temor, cortado en grupos de
    PERSONAS_EN_EL_MAPA personas en promedio. Cada grupo guarda sus miembros del más típico al menos."""
    import math
    import numpy as np
    from scipy.cluster.hierarchy import fcluster, linkage
    ids = [i for i, t in tarjetas.items() if tiene_traba(t)]
    V = np.asarray(vectores([texto_del_segmento(tarjetas[i]) for i in ids]))
    k = max(1, math.ceil(len(ids) / PERSONAS_EN_EL_MAPA))
    etiquetas = fcluster(linkage(V, method="ward"), k, criterion="maxclust")
    miembros = {}
    for i, e, v in zip(ids, etiquetas, V):
        miembros.setdefault(int(e), []).append((i, v))
    segmentos, asignaciones = [], {}
    for n, (_, ms) in enumerate(sorted(miembros.items(), key=lambda x: -len(x[1])), start=1):
        centro = np.mean([v for _, v in ms], axis=0)
        sid = f"S{n:03d}"
        segmentos.append({"id": sid, "tipicos": [i for i, v in sorted(ms, key=lambda m: -float(m[1] @ centro))], "corte": k})
        asignaciones |= {i: sid for i, _ in ms}
    return segmentos, asignaciones


# --- N · Quiénes son (LLM) y T · de qué es la traba (otro llamado) ------------------------------

def linea_de_persona(t: dict, todos: dict) -> str:
    return f"[{t['id']}] {todos[t['producto']]['busqueda']} | " + " | ".join(f"{c}: {t[c]}" for c in CAMPOS_DEL_SEGMENTO if t.get(c))


PARTES = ("quienes", "quieren_resolver", "hacen", "sufren")


def frase(s: dict) -> str:
    return f"{s['quienes']} que quieren resolver {s['quieren_resolver']}, hacen {s['hacen']}, pero sufren {s['sufren']}"


def errores_de_nombre(d: dict, miembros: set[str], tarjetas: dict, todos: dict) -> list[str]:
    """Guardrail del paso N: si comparten, la frase está completa y la sostienen voces del grupo
    de al menos 2 búsquedas (2 personas en cada una)."""
    if d.get("comparten") is False:
        return []
    errores = [f"falta {p}" for p in PARTES if not str(d.get(p, "")).strip()]
    citadas = [i for i in dict.fromkeys(d.get("personas") or [])]
    errores += [f"cita a alguien que no es del grupo: {i}" for i in citadas if i not in miembros]
    if not cruza_busquedas([todos[tarjetas[i]["producto"]]["busqueda"] for i in citadas if i in miembros]):
        errores.append(f"tiene que citar al menos {MIN_PERSONAS_POR_BUSQUEDA} personas de cada una de al menos "
                       f"{MIN_BUSQUEDAS_POR_GRUPO} búsquedas distintas")
    return errores


def nombrar(cliente, segmento: dict, tarjetas: dict, todos: dict, traza: list) -> dict:
    leidas = segmento["tipicos"][:PERSONAS_EN_EL_MAPA]
    prompt = (f"{SKILL_N.read_text(encoding='utf-8')}\n\n---\n\nPERSONAS DEL GRUPO ({len(segmento['tipicos'])}; "
              f"estas son las {len(leidas)} más típicas)\n" + "\n".join(linea_de_persona(tarjetas[i], todos) for i in leidas)
              + "\n\nRespondé SOLO con el JSON de la salida.")
    miembros = set(leidas)
    validar = lambda d: {"segmento": e} if (e := errores_de_nombre(d, miembros, tarjetas, todos)) else {}
    d = con_reintento(cliente, prompt, validar, traza, f"N {segmento['id']}")
    if d.get("comparten") is False or errores_de_nombre(d, miembros, tarjetas, todos):
        return {"comparten": False, "razon": d.get("razon", "no pasó el guardrail")}
    return {"comparten": True, **{p: d[p] for p in PARTES}, "personas": list(dict.fromkeys(d["personas"]))}


def juzgar_traba(cliente, nombre: dict, traza: list, etiqueta: str) -> dict:
    """Solo la frase: no sabe de qué productos ni de qué personas salió."""
    prompt = (f"{SKILL_T.read_text(encoding='utf-8')}\n\n---\n\nSEGMENTO\n{frase(nombre)}\n\nRespondé SOLO con el JSON de la salida.")
    validar = lambda d: {} if d.get("traba") in ("problema", "compra") else {"traba": ["tiene que ser problema o compra"]}
    d = con_reintento(cliente, prompt, validar, traza, f"T {etiqueta}")
    return {"traba": d.get("traba"), "razon_traba": d.get("razon", "")}


def personas_de_la_particion(cliente, particion: str, traza: list) -> dict:
    """Tarjetas, grupos y segmentos de la partición; se calculan una vez y se guardan."""
    archivo = RAIZ / f"data/serendipia/personas_{particion}_api.json"
    guardado = json.loads(archivo.read_text(encoding="utf-8")) if archivo.exists() else {}
    guardar = lambda: archivo.write_text(json.dumps(guardado, ensure_ascii=False, indent=1), encoding="utf-8")
    leidos = {t["producto"] for t in guardado.get("tarjetas", [])}
    if "tarjetas" not in guardado or set(productos(particion)) - leidos:
        # Solo se leen los productos nuevos (la partición creció); los ya leídos no se repiten.
        guardado["tarjetas"] = guardado.get("tarjetas", []) + tarjetas_de_la_particion(cliente, particion, traza, saltear=leidos)
        guardado.pop("agrupacion", None)
        guardar()
    guardado.pop("trabajos", None)
    if guardado.get("agrupacion") != AGRUPACION:
        tarjetas = {t["id"]: t for t in guardado["tarjetas"]}
        todos = productos()
        segmentos, asignaciones = agrupar(tarjetas)
        cruzan = [s for s in segmentos if cruza_busquedas([todos[tarjetas[i]["producto"]]["busqueda"] for i in s["tipicos"]])]
        nombres = en_paralelo(lambda s: nombrar(cliente, s, tarjetas, todos, traza), cruzan)
        for s, n in zip(cruzan, nombres):
            s |= n
        con_nombre = [s for s in cruzan if s["comparten"]]
        for s, t in zip(con_nombre, en_paralelo(lambda s: juzgar_traba(cliente, s, traza, s["id"]), con_nombre)):
            s |= t
        guardado |= {"agrupacion": AGRUPACION, "segmentos": segmentos, "asignaciones": asignaciones}
        guardar()
    return guardado


# --- El mapa de empatía de un grupo (código) -------------------------------------------------

def eleccion_en_la_busqueda(captura: dict | None) -> dict:
    """Voto con los pies en una búsqueda: lo que se elige y lo que se ofrece y se deja pasar."""
    if not captura:
        return {"elegidas": [], "dejadas": []}
    pubs = [p for p in captura["publicaciones"] if p.get("precio")]
    fila = lambda p: f"{p['titulo'][:70]} | ${p['precio']:,} | +{p['vendidos']}"
    return {"elegidas": [fila(p) for p in sorted((p for p in pubs if p["vendidos"] >= 100), key=lambda p: -p["vendidos"])[:ALTERNATIVAS_QUE_VE]],
            "dejadas": [fila(p) for p in pubs if p["vendidos"] <= 25 and not p["internacional"]][:ALTERNATIVAS_QUE_VE]}


def es_segmento_valido(segmento: dict) -> bool:
    """Lo nombró el paso N (comparten un problema, con voces de 2 búsquedas) y su traba es del problema."""
    return segmento.get("comparten") is True and segmento.get("traba") == "problema"


def mapa_de_empatia(segmento: dict, miembros: list[dict], todos: dict, capturas: dict) -> dict:
    """Lo que el paso B lee del segmento: quiénes son (la frase del paso N), qué eligen y qué
    dejan pasar, qué ven, y qué dicen, temen y les duele."""
    le_sale_mal = tiene_traba
    por_producto = Counter(t["producto"] for t in miembros)
    busquedas = sorted({todos[pid]["busqueda"] for pid in por_producto})
    # primero aquellas a las que algo les sale mal, repartidas entre productos
    orden = sorted(miembros, key=lambda t: (not le_sale_mal(t), t["id"]))
    rondas, vistas = {}, []
    for t in orden:
        rondas.setdefault(t["producto"], []).append(t)
    while len(vistas) < min(PERSONAS_EN_EL_MAPA, len(miembros)):
        for pid in list(rondas):
            if rondas[pid] and len(vistas) < PERSONAS_EN_EL_MAPA:
                vistas.append(rondas[pid].pop(0))
    return {"segmento": segmento["id"], **{p: segmento.get(p) for p in PARTES},
            "personas": len(miembros), "les_sale_mal": sum(map(le_sale_mal, miembros)),
            "compraron": sum(t["eligio"] for t in miembros), "dudan": sum(not t["eligio"] for t in miembros),
            "productos": {pid: {"titulo": todos[pid]["titulo"][:70], "vendidos": todos[pid]["vendidos"],
                                "precio": todos[pid]["precio"], "personas": n} for pid, n in por_producto.most_common()},
            "busquedas": {b: eleccion_en_la_busqueda(capturas.get(b)) for b in busquedas},
            "personas_por_busqueda": dict(Counter(todos[t["producto"]]["busqueda"] for t in miembros)),
            "voces": [{"id": t["id"], **{c: t[c] for c in CAMPOS if t[c]}} for t in vistas]}


def es_segmento_suficiente(mapa: dict) -> bool:
    """Tiene la evidencia que el paso B necesita: 2 personas en cada una de 2 búsquedas."""
    return sum(n >= MIN_PERSONAS_POR_BUSQUEDA for n in mapa["personas_por_busqueda"].values()) >= MIN_BUSQUEDAS_POR_GRUPO
