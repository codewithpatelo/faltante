"""Demo del Patrón Workflow, paso a paso, sobre un grupo de la partición de test.

Dos modos:
  reproducir (por defecto)  recorre la corrida 1 de test con sus salidas guardadas; no necesita claves.
                            Escribe una página y la abre en el navegador.
  vivo                      corre el Workflow de verdad: DeepSeek lee personas, arma el lienzo, propone y
                            chequea restricciones; Claude Haiku juzga competidores; Apify busca en 1688 por
                            imagen; Claude Sonnet juzga si es el mismo producto; el embudo decide. La página
                            muestra cada paso cuando termina. Necesita DEEPSEEK_API_KEY, ANTHROPIC_API_KEY y
                            APIFY_TOKEN. Mercado Libre se capturó con un navegador: usa las capturas guardadas, y
                            un producto cuya búsqueda no está capturada queda en «falta dato», como en el Workflow.

    python demo/demo.py                       # reproducir; se navega por los 43 grupos
    python demo/demo.py --modo vivo --grupo S046
"""
import argparse
import json
import queue
import sys
import threading
import webbrowser
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from harness import converger as C  # noqa: E402

S = RAIZ / "data/serendipia"
PART = "escala_test"
PLANTILLA = RAIZ / "demo/plantilla.html"
# costo de la corrida 1 por modelo (trazas y API de Apify; igual que data/evaluacion/test2/repeticiones.py)
COSTOS_CORRIDA_1 = {"deepseek": 0.9719, "haiku": 0.5499, "sonnet": 5.863, "apify": 2.7796}


def ev(tipo: str, espera: int = 0, **k) -> dict:
    return {"tipo": tipo, "espera": espera, **k}


def leer(nombre: str) -> dict:
    return json.loads((S / nombre).read_text(encoding="utf-8"))


def resenas() -> dict:
    return {u: n for f in sorted((RAIZ / "data/capturas").glob("captura_resenas_*.json"))
            for u, n in json.loads(f.read_text(encoding="utf-8"))["resenas"].items()}


def corrida_resumen() -> dict:
    emp, hip = leer(f"emprender_{PART}.json"), leer(f"hipotesis_{PART}.json")
    return {"personas": emp["personas"], "grupos": emp["grupos"], "cruzan": emp["grupos_que_cruzan_busquedas"],
            "lienzos": sum(1 for s in emp["segmentos"] if s.get("productos")),
            "productos": sum(len(g["productos"]) for g in hip["grupos"]), "hipotesis": len(hip["ranking"])}


# --- Eventos comunes a los dos modos ---------------------------------------------------------------

def eventos_lienzo(lienzo: dict, espera: int) -> list[dict]:
    return [ev("lienzo", espera, parte=k, texto=x["texto"] if isinstance(x, dict) else x)
            for k in ("jobs", "pains", "gains") for x in lienzo.get(k, [])[:5]]


def evento_mapa(lienzo: dict, prods: list[dict], espera: int) -> dict:
    """El otro lado del lienzo: qué dolores alivian y qué ganancias crean los productos propuestos."""
    texto = lambda k, i: (lienzo[k][i]["texto"] if isinstance(lienzo[k][i], dict) else lienzo[k][i]) if 0 <= i < len(lienzo[k]) else None  # noqa: E731
    uno = lambda k, campo: list(dict.fromkeys(t for p in prods for i in p.get(campo) or [] if (t := texto(k, i))))  # noqa: E731
    return ev("mapa", espera, alivia=uno("pains", "alivia"), crea=uno("gains", "crea"))


def eventos_embudo(p: dict, r: dict, hipotesis: str | None, fotos: list | None, espera: int) -> list[dict]:
    """Los chequeos de un producto: pasa los anteriores al que lo detuvo y muere ahí, o queda como hipótesis."""
    out = [ev("foco", espera, id=p["id"])]
    etapa = 7 if r["estado"] == "hipótesis" else int((r["en"] or "7")[0])
    out += [ev("chip", espera // 3, id=p["id"], texto=f"{k} ✓", clase="ok") for k in range(2, min(etapa, 7))]
    if r["estado"] != "hipótesis":
        out.append(ev("muere", espera, id=p["id"], en=r["en"], motivo=r["motivo"], estado=r["estado"]))
        return out
    o, mg = r["evidencia"]["oportunidad"], r["evidencia"]["margen"]["escenarios"]["base"]
    out.append(ev("chip", espera // 3, id=p["id"], texto=f"6 ✓ margen {mg['margen_neto_pct']}%", clase="ok"))
    out.append(ev("vive", espera, id=p["id"], producto=p["producto"], lote=o["lote"], costo_puesto=o["costo_puesto_ars"], precio=o["precio_ars"],
                  ganancia=o["ganancia_esperada_del_lote_ars"], prob=o["probabilidad_de_superar_el_piso"], hipotesis=hipotesis, fotos=fotos or []))
    return out


# --- Reproducir la corrida 1 de test ---------------------------------------------------------------

def fotos_validacion() -> dict:
    """Las fotos ya bajadas para la validación humana (las hipótesis de test), por id de producto."""
    v = json.loads((RAIZ / "data/evaluacion/test2/validacion.json").read_text(encoding="utf-8"))
    clave = json.loads((RAIZ / "data/evaluacion/test2/validacion_clave.json").read_text(encoding="utf-8"))
    dato = lambda f: f"data:{f['media_type']};base64,{f['data']}" if f else None  # noqa: E731
    return {clave[x["n"]]["id"]: [dato(m["foto"]) for m in x["ml"]] + [dato(o["foto"]) for o in x["o1688"]]
            for x in v if clave[x["n"]]["corrida"] == PART}


def reproducir(grupo: str):
    emp, par, hip = leer(f"emprender_{PART}.json"), leer(f"emparejados_{PART}.json"), leer(f"hipotesis_{PART}.json")
    tarjetas = {t["id"]: t for t in leer(f"personas_{PART}_api.json")["tarjetas"]}
    seg = next(s for s in emp["segmentos"] if s["id"] == grupo)
    g = next(x for x in hip["grupos"] if x["id"] == grupo)
    fotos, rank, cc = fotos_validacion(), {r["id"]: r["hipotesis"] for r in hip["ranking"]}, COSTOS_CORRIDA_1
    filas = dict(zip((p["id"] for p in seg["productos"]), g["productos"]))
    yield ev("paso", 600, i=0, titulo="Leer a cada persona", sub="skills/leer_personas · DeepSeek cita el texto de cada opinión o pregunta")
    yield ev("costo", 0, usd=cc["deepseek"] * .45)
    for i in seg["personas"][:16]:
        t = tarjetas.get(i)
        if t and t.get("fragmento"):
            yield ev("persona", 380, cita=t["fragmento"], quiere=t.get("quiere_lograr"), dolor=t.get("dolor"))
    yield ev("paso", 1200, i=1, titulo="Agrupar por el problema que comparten", sub="código · personas parecidas, de búsquedas distintas")
    yield ev("grupo", 400, personas=seg["personas_del_grupo"], busquedas=seg["busquedas"])
    yield ev("paso", 2600, i=2, titulo="Lienzo de propuesta de valor", sub="skills/armar_lienzo · " + g["enunciado"][:150] + "…")
    yield ev("costo", 0, usd=cc["deepseek"] * .65)
    yield from eventos_lienzo(seg["lienzo"], 260)
    yield ev("paso", 1500, i=3, titulo="Proponer qué traer", sub="skills/proponer_productos · categorías distintas que alivian los dolores")
    yield ev("costo", 0, usd=cc["deepseek"] * .9)
    for p in seg["productos"]:
        yield ev("producto", 520, id=p["id"], producto=p["producto"], categoria=p.get("categoria"))
    yield evento_mapa(seg["lienzo"], seg["productos"], 600)
    yield ev("paso", 3000, i=4, titulo="¿Se puede traer?", sub="skills/chequear_restricciones · otra llamada, que no sabe para quién son")
    yield ev("costo", 0, usd=cc["deepseek"])
    for p in seg["productos"]:
        rg = (p.get("restriccion") or {}).get("regimen") or "—"
        yield ev("chip", 300, id=p["id"], texto="1 · " + rg, clase="no" if rg == "prohibido" else "ok")
    yield ev("paso", 800, i=5, titulo="Lo que ya se vende", sub="capturas de Mercado Libre · líderes, ventas y concentración")
    for p in seg["productos"]:
        m = (filas[p["id"]].get("evidencia") or {}).get("mercado_libre")
        if m:
            yield ev("chip", 450, id=p["id"], texto=f"{m['lideres']} líderes · {m['vendidos_de_los_lideres']:,} vendidos · HHI {m['hhi']}".replace(",", "."), clase="i")
    yield ev("paso", 800, i=6, titulo="¿Qué publicaciones compiten de verdad?", sub="skills/juzgar_equivalencia · Claude Haiku, no sabe quién propuso")
    yield ev("costo", 0, usd=cc["deepseek"] + cc["haiku"])
    for p in seg["productos"]:
        if par["competidores"].get(p["id"]) is not None:
            yield ev("chip", 400, id=p["id"], texto=f"{len(par['competidores'][p['id']])} compiten", clase="i")
    yield ev("paso", 700, i=7, titulo="Buscar en 1688 por imagen", sub="Apify · la foto del líder de Mercado Libre contra las fábricas chinas")
    yield ev("costo", 0, usd=cc["deepseek"] + cc["haiku"] + cc["apify"])
    for p in seg["productos"]:
        prov = (filas[p["id"]].get("evidencia") or {}).get("proveedor_1688")
        if prov:
            yield ev("chip", 450, id=p["id"], texto=f"{prov['ofertas_vistas']} ofertas", clase="o")
    yield ev("paso", 700, i=8, titulo="¿Es el mismo producto?", sub="skills/mismo_producto · Claude Sonnet mira las fotos")
    yield ev("costo", 0, usd=sum(cc.values()))
    for p in seg["productos"]:
        v = [o["veredicto"] for f in par["fotos"].values() if f["busqueda"] == p["busqueda_ml"] for o in f["ofertas"].values()]
        if v:
            yield ev("chip", 300, id=p["id"], texto=f"{v.count('mismo')} mismo · {v.count('variante')} variante · {v.count('otro')} otro",
                     clase="ok" if v.count("mismo") else "no")
            if fotos.get(p["id"]):
                yield ev("fotos", 300, id=p["id"], fotos=fotos[p["id"]])
    yield ev("paso", 900, i=9, titulo="Los seis chequeos", sub="código · cada producto muere en el primero que no pasa")
    for p in seg["productos"]:
        yield from eventos_embudo(p, filas[p["id"]], rank.get(p["id"]), fotos.get(p["id"]), 700)
    yield ev("fin", 1500)


# --- En vivo --------------------------------------------------------------------------------------

def en_vivo(grupo: str):
    from harness import emparejar as M
    from harness import emprender as E
    from harness import personas as P
    from harness import proveedores as PR
    from harness.modelo import Claude, clientes, costo, en_paralelo
    from harness.voces import productos
    cliente, juez = clientes()
    haiku, sonnet = Claude(M.MODELO_DE_COMPETIDORES), Claude(M.MODELO)
    tr = {"propone": [], "restricciones": [], "haiku": [], "sonnet": []}

    def gasto():
        usd = costo(tr["propone"], cliente.modelo)["usd"] + costo(tr["restricciones"], juez.modelo)["usd"]
        usd += costo(tr["haiku"], haiku.modelo)["usd"] + costo(tr["sonnet"], sonnet.modelo)["usd"]
        return ev("costo", usd=usd + sum(PR.COSTOS))
    todos = productos()
    gente = P.personas_guardadas(PART)
    tarjetas = {t["id"]: t for t in gente["tarjetas"]}
    s = next(x for x in gente["segmentos"] if x["id"] == grupo)
    miembros = [tarjetas[i] for i in s["tipicos"]]

    # A · leer personas: una tanda de cada uno de los dos productos que más personas aportan al grupo
    yield ev("paso", i=0, titulo="Leer a cada persona", sub="skills/leer_personas · DeepSeek, en vivo")
    origen = [pid for pid, _ in Counter(t["producto"] for t in miembros).most_common(2)]
    tandas = [(todos[pid], dict(list(P.voces_a_leer(todos[pid]).items())[:P.VOCES_POR_LLAMADA])) for pid in origen]
    for leidas in en_paralelo(lambda t: P.tarjetas_de_una_tanda(cliente, t[0], t[1], tr["propone"]), tandas):
        for t in leidas[:8]:
            yield ev("persona", cita=t["fragmento"], quiere=t.get("quiere_lograr"), dolor=t.get("dolor"))
    yield gasto()

    # S · el grupo (código, sobre las tarjetas de toda la partición)
    busquedas = sorted({todos[t["producto"]]["busqueda"] for t in miembros})
    yield ev("paso", i=1, titulo="Agrupar por el problema que comparten", sub="código · personas parecidas, de búsquedas distintas")
    yield ev("grupo", personas=len(s["tipicos"]), busquedas=busquedas)

    # L · lienzo
    yield ev("paso", i=2, titulo="Lienzo de propuesta de valor", sub="skills/armar_lienzo · DeepSeek, en vivo")
    lz = E.armar_lienzo(cliente, s, tarjetas, todos, tr["propone"])
    yield gasto()
    if not lz.get("comparten"):
        yield ev("fin", texto="El modelo descartó el grupo: no comparten un problema.")
        return
    yield from eventos_lienzo(lz["lienzo"], 0)
    seg = {"id": s["id"], "personas_del_grupo": len(s["tipicos"]), "busquedas": busquedas, **lz}

    # P · productos
    ml = C.capturas("captura_ml_*.json")
    yield ev("paso", i=3, titulo="Proponer qué traer", sub="skills/proponer_productos · DeepSeek, en vivo")
    prods = E.proponer_productos(cliente, seg, E.hoy_compran(s, miembros, todos, ml), tr["propone"])
    yield gasto()
    for p in prods:
        yield ev("producto", id=p["id"], producto=p["producto"], categoria=p.get("categoria"))
    yield evento_mapa(lz["lienzo"], prods, 0)

    # R · restricciones
    yield ev("paso", i=4, titulo="¿Se puede traer?", sub="skills/chequear_restricciones · en vivo, no sabe para quién son")
    prods = [{**p, "restriccion": r} for p, r in zip(prods, E.chequear_restricciones(juez, prods, tr["restricciones"], s["id"]))]
    yield gasto()
    for p in prods:
        rg = (p["restriccion"] or {}).get("regimen") or "—"
        yield ev("chip", id=p["id"], texto="1 · " + rg, clase="no" if rg == "prohibido" else "ok")

    # Mercado Libre: capturas guardadas
    yield ev("paso", i=5, titulo="Lo que ya se vende", sub="capturas de Mercado Libre guardadas · líderes, ventas y concentración")
    vivos = [p for p in prods if (p["restriccion"] or {}).get("regimen") != "prohibido"]
    for p in vivos:
        loc = C.locales(ml.get(p["busqueda_ml"]))
        yield ev("chip", id=p["id"], texto=f"{len(loc)} publicaciones locales" if loc else "búsqueda sin capturar", clase="i" if loc else "no")
    capturados = [p for p in vivos if C.locales(ml.get(p["busqueda_ml"]))]

    # Haiku · competidores
    yield ev("paso", i=6, titulo="¿Qué publicaciones compiten de verdad?", sub="skills/juzgar_equivalencia · Claude Haiku, en vivo")
    pubs = lambda p: sorted(C.locales(ml[p["busqueda_ml"]]), key=lambda x: -x["vendidos"])[:M.MAX_PUBLICACIONES]  # noqa: E731
    compiten = dict(zip((p["id"] for p in capturados),
                        en_paralelo(lambda p: M.juzgar_con_marca(haiku, p["producto"], p["como"], pubs(p), tr["haiku"]), capturados)))
    yield gasto()
    for p in capturados:
        yield ev("chip", id=p["id"], texto=f"{len(compiten[p['id']])} compiten", clase="i")

    # Apify · 1688 por imagen, solo para los que llegan hasta ahí
    sin_1688 = {p["id"]: C.converger_producto(p, ml, {}, {"cny_por_usd": 1.0, "ars_por_usd": 1.0}, {}, resenas(), compiten.get(p["id"]))
                for p in capturados}                     # mismo recurso que harness.proveedores.pendientes
    a_buscar = {p["busqueda_ml"]: C.fotos_de(C.sin_marca(C.lideres(ml[p["busqueda_ml"]], compiten[p["id"]]), compiten[p["id"]]))
                for p in capturados if "1688" in (sin_1688[p["id"]]["motivo"] or "")}
    yield ev("paso", i=7, titulo="Buscar en 1688 por imagen", sub=f"Apify · en vivo, {sum(map(len, a_buscar.values()))} fotos de líderes")
    de = {f: b for b, fs in a_buscar.items() for f in fs}
    c1688 = {b: {"fuente": "imagen", "imagenes": fs, "ofertas": []} for b, fs in a_buscar.items()}
    for f in (PR.buscar(list(de)) if de else []):
        if (f.get("priceMin") or f.get("price")) and f.get("searchImageUrl") in de:
            c1688[de[f["searchImageUrl"]]]["ofertas"].append(PR.oferta(f))
    yield gasto()
    for p in capturados:
        if p["busqueda_ml"] in c1688:
            yield ev("chip", id=p["id"], texto=f"{len(c1688[p['busqueda_ml']]['ofertas'])} ofertas", clase="o")

    # Sonnet · ¿mismo producto?
    yield ev("paso", i=8, titulo="¿Es el mismo producto?", sub="skills/mismo_producto · Claude Sonnet, en vivo")
    casos = M.pares(ml, c1688)
    juicios = {c["foto"]: {"busqueda": c["busqueda"], **j} for c, j in zip(casos, en_paralelo(lambda c: M.juzgar(sonnet, c, tr["sonnet"]), casos)) if j}
    yield gasto()
    for p in capturados:
        v = [o["veredicto"] for j in juicios.values() if j["busqueda"] == p["busqueda_ml"] for o in j["ofertas"].values()]
        if v:
            yield ev("chip", id=p["id"], texto=f"{v.count('mismo')} mismo · {v.count('variante')} variante · {v.count('otro')} otro",
                     clase="ok" if v.count("mismo") else "no")
            fotos = [c["foto"] for c in casos if c["busqueda"] == p["busqueda_ml"]][:1]
            fotos += [o["imagen"] for c in casos if c["busqueda"] == p["busqueda_ml"] for o in c["ofertas"]
                      if juicios.get(c["foto"], {}).get("ofertas", {}).get(o["id"], {}).get("veredicto") == "mismo"][:2]
            yield ev("fotos", id=p["id"], fotos=fotos)

    # El embudo, con el tipo de cambio del día
    yield ev("paso", i=9, titulo="Los seis chequeos", sub="código · tipo de cambio del día · cada producto muere en el primero que no pasa")
    cambio, rs = PR.cambios(), resenas()
    vistos, demanda = set(), 0
    for p in capturados:
        for x in C.lideres(ml[p["busqueda_ml"]], compiten[p["id"]]):
            if x["url"] not in vistos:
                vistos.add(x["url"])
                demanda += x["vendidos"]
    for p in prods:
        if p not in capturados:
            r = (C.converger_producto(p, ml, c1688, cambio, juicios, rs, None) if p in vivos else
                 {"estado": "descartado", "en": "1 restricciones", "motivo": "prohibido", "evidencia": {}})
        else:
            r = C.converger_producto(p, ml, c1688, cambio, juicios, rs, compiten[p["id"]])
            if r["estado"] != "descartado" and demanda < C.DEMANDA_MINIMA:
                r = {**r, "estado": "descartado", "en": "2 demanda", "motivo": f"los líderes de sus productos vendieron {demanda} (< {C.DEMANDA_MINIMA})"}
        h = C.hipotesis(seg, p, r) if r["estado"] == "hipótesis" else None
        yield from eventos_embudo(p, r, h, [], 0)
    yield gasto()
    yield ev("fin")


# --- Servir ---------------------------------------------------------------------------------------

def grupos_con_productos() -> list[dict]:
    """Los grupos de la corrida 1 de test que llegaron a proponer productos, con sus hipótesis."""
    emp, hip = leer(f"emprender_{PART}.json"), leer(f"hipotesis_{PART}.json")
    por_id = {g["id"]: g for g in hip["grupos"]}
    return [{"id": s["id"], "titulo": por_id[s["id"]]["enunciado"], "personas": s["personas_del_grupo"],
             "hipotesis": sum(p["estado"] == "hipótesis" for p in por_id[s["id"]]["productos"])}
            for s in emp["segmentos"] if s.get("productos") and s["id"] in por_id]


def pagina(modo: str, eventos: dict | None, inicial: str, grupos: list | None = None) -> str:
    datos = {"modo": modo, "corrida": corrida_resumen(), "eventos": eventos, "inicial": inicial, "grupos": grupos or []}
    return PLANTILLA.read_text(encoding="utf-8").replace("/*DATOS*/null", json.dumps(datos, ensure_ascii=False))


def servir_en_vivo(grupo: str, puerto: int):
    cola: queue.Queue = queue.Queue()

    def correr():
        try:
            for e in en_vivo(grupo):
                cola.put(e)
        except Exception as e:                                  # se muestra en la página en vez de morir en silencio
            cola.put(ev("error", texto=f"{type(e).__name__}: {str(e)[:300]}"))
        cola.put(None)
    html = pagina("vivo", None, grupo).encode("utf-8")

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path.startswith("/eventos"):
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                threading.Thread(target=correr, daemon=True).start()
                while (e := cola.get()) is not None:
                    self.wfile.write(f"data: {json.dumps(e, ensure_ascii=False)}\n\n".encode("utf-8"))
                    self.wfile.flush()
                self.wfile.write(b"event: cierre\ndata: {}\n\n")
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html)
    url = f"http://localhost:{puerto}/"
    print(f"Demo en vivo en {url} (Ctrl+C para cortar)")
    webbrowser.open(url)
    ThreadingHTTPServer(("localhost", puerto), H).serve_forever()


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--modo", choices=("reproducir", "vivo"), default="reproducir")
    a.add_argument("--grupo", default="S046")
    a.add_argument("--puerto", type=int, default=8765)
    a.add_argument("--salida", default=str(RAIZ / "demo/faltante_demo.html"))
    a.add_argument("--no-abrir", action="store_true")
    x = a.parse_args()
    if x.modo == "vivo":
        servir_en_vivo(x.grupo, x.puerto)
        return
    grupos = grupos_con_productos()
    eventos = {g["id"]: list(reproducir(g["id"])) for g in grupos}
    Path(x.salida).write_text(pagina("reproducir", eventos, x.grupo, grupos), encoding="utf-8")
    print(f"{x.salida}: {len(grupos)} grupos de la corrida 1 de test; arranca en {x.grupo}")
    if not x.no_abrir:
        webbrowser.open(Path(x.salida).resolve().as_uri())


if __name__ == "__main__":
    main()
