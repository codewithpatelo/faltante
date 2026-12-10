"""El Patrón ReAct: el mismo objetivo, los mismos datos y la misma salida que los otros dos brazos, pero el
camino lo elige el modelo. En cada vuelta razona, pide una herramienta, ve el resultado y decide la próxima
(Yao et al., 2023). Es la variante intermedia entre el Patrón Workflow (harness/emprender.py: el código fija
los pasos) y el Patrón One-Shot (data/evaluacion/test2/de_una.py: una sola llamada); diagrama en docs/react.svg.

Recibe lo mismo que el One-Shot (el objetivo, el proceso descripto y el formato de salida de de_una.md), pero
no recibe los datos en el prompt: los lee con herramientas cuando quiere, y además puede consultar lo que depende
del producto que elige y el One-Shot tiene que estimar: las ofertas de 1688 y las reseñas de los líderes. Las
herramientas de afuera son las mismas que las del Workflow (1688 por imagen y tipo de cambio, docs/react.svg); el
margen no es una herramienta: lo calculan los filtros, como en el Workflow. Las herramientas son funciones del programa que
ya existen; ninguna juzga. Lo que entrega pasa después por los mismos filtros (harness/converger.py), con los
mismos jueces, como las hipótesis de los otros dos brazos: quien propone no mide.

    leer_skill         los 4 skills del Workflow, por si quiere seguir uno
    listar_busquedas   las búsquedas de la partición y sus productos ancla
    leer_voces         opiniones y preguntas de un producto ancla (harness/personas.py, como el One-Shot)
    ver_busqueda_ml    lo que se ofrece en una búsqueda capturada de Mercado Libre, con las reseñas capturadas
    buscar_1688        ofertas de 1688 parecidas a la foto de los líderes de una búsqueda capturada (Apify)
    tipo_de_cambio     yuanes y pesos por dólar de la captura de 1688 de la partición
    entregar           cierra la corrida; el código valida el formato y, si falla, devuelve los errores

Topes a la vista, abajo. Al llegar a uno, el agente tiene VUELTAS_PARA_ENTREGAR vueltas para entregar; si no
entrega, la corrida queda con 0 hipótesis (como una corrida del One-Shot que devuelve JSON inválido).

Guarda data/serendipia/emprender_<particion>_react<sufijo>.json, con la forma que lee harness/converger.py y la
trayectoria entera (cada llamada, sus argumentos y lo que devolvió).

    DEEPSEEK_API_KEY=... APIFY_TOKEN=... python -m harness.react escala_dev
"""

from __future__ import annotations

import json
import re
import sys
import time

from harness import converger as C
from harness import semillas as S
from harness.emprender import CHINO, NECESARIOS, REGIMENES, al_formato_del_programa
from harness.modelo import RespuestaCortada, cliente_llm, costo, costos
from harness.personas import voces_a_leer
from harness.voces import RAIZ, productos

# --- Topes (se pueden ajustar en dev; quedan fijos en el prerregistro de test) -----------------------------
# Presupuesto del experimento: unos USD 100 en total (pilotos en dev y corridas de test, con los jueces de los
# filtros). Unas 7 corridas: hasta USD 8 de modelo y USD 3 de Apify cada una, y lo que cuesten los jueces después.
MAX_VUELTAS = 80                # llamadas al modelo por corrida
MAX_USD_LLM = 8.00              # lo que gasta el modelo que propone (DeepSeek, a precio sin caché: es una cota)
MAX_FOTOS_1688 = 240            # fotos mandadas a Apify por corrida: ~USD 0,013 cada una (2,78 por 218 en la corrida 1
                                # de test del Workflow), unos USD 3; el Workflow buscó entre 158 y 232 por corrida
VUELTAS_PARA_ENTREGAR = 2       # vueltas que tiene, una vez avisado del tope, para llamar a `entregar`
MAX_TOKENS_POR_VUELTA = 32000   # razonar y pedir una herramienta; la entrega final es lo más largo
MAX_TOKENS_DE_CONTEXTO = 450_000  # el historial crece con cada observación y se reenvía entero: leer las voces de los 133
                                  # productos de dev son ~570 mil tokens. El One-Shot mandó 535 mil en un prompt y anduvo;
                                  # se avisa antes, con margen para las vueltas de la entrega
PUBLICACIONES_QUE_VE = 30       # de cada búsqueda, como ven el mercado el Workflow y el One-Shot
OFERTAS_QUE_VE = 10             # de 1688, por búsqueda: las primeras, que 1688 ordena por parecido con la foto

PROMPT_ONE_SHOT = RAIZ / "data/evaluacion/test2/de_una.md"
SKILLS = ("leer_personas", "armar_lienzo", "proponer_productos", "chequear_restricciones")   # los 4 del Workflow
DESTINO = "data/serendipia/emprender_{particion}_react{sufijo}.json"
PRERREGISTRO_DE_TEST = RAIZ / "data/evaluacion/test3/PRERREGISTRO.md"


def _f(nombre: str, descripcion: str, propiedades: dict | None = None, requeridas: tuple = ()) -> dict:
    return {"type": "function", "function": {"name": nombre, "description": descripcion, "parameters": {
        "type": "object", "properties": propiedades or {}, "required": list(requeridas)}}}


NUM, TXT = {"type": "number"}, {"type": "string"}
ESQUEMAS = [
    _f("leer_skill", "Las instrucciones de uno de los pasos del proceso, como las sigue el Workflow.",
       {"nombre": {"type": "string", "enum": list(SKILLS)}}, ("nombre",)),
    _f("listar_busquedas", "Las búsquedas de Mercado Libre de los datos, cada una con sus productos ancla (id, título, "
                           "precio, vendidos y cuántas voces tiene), si su listado está capturado y si tiene foto de los líderes "
                           "(sin foto no se puede buscar en 1688 durante la corrida)."),
    _f("leer_voces", "Las opiniones (o) y preguntas (p) de un producto ancla, con su id para citarlas.",
       {"producto": TXT}, ("producto",)),
    _f("ver_busqueda_ml", "Lo que hoy se ofrece en una búsqueda de Mercado Libre capturada: título, precio, «+N vendidos», "
                          "si llega por Compra Internacional y cuántas reseñas tiene (null si no se capturaron). Solo "
                          "búsquedas capturadas; una búsqueda nueva se puede proponer igual y se captura después de la corrida.",
       {"busqueda": TXT}, ("busqueda",)),
    _f("buscar_1688", "Busca en 1688 por imagen, con la foto de los líderes de una búsqueda de Mercado Libre capturada "
                      "con foto (con_foto en listar_busquedas); sin foto, la verificación en 1688 se hace después de la "
                      "corrida, como en el Workflow. "
                      "Devuelve las ofertas parecidas: precio en yuanes, pedido mínimo, escalones por cantidad, peso. "
                      "Parecido no es igual: puede traer repuestos o versiones más simples. Cuesta dinero (Apify) y "
                      f"tiene un tope de {MAX_FOTOS_1688} fotos por corrida.", {"busqueda": TXT}, ("busqueda",)),
    _f("tipo_de_cambio", "Yuanes y pesos (oficial, venta) por dólar."),
    _f("entregar", "Termina la corrida con las hipótesis que pasan todos los descartes, en el formato de <salida>. "
                   "Una lista vacía es una respuesta válida.",
       {"hipotesis": {"type": "array", "items": {"type": "object"}}}, ("hipotesis",)),
]

HERRAMIENTAS_Y_FUENTES = f"""<fuentes>
No tenés los datos en este mensaje: los leés con herramientas, cuando y cuanto quieras. Empezá por
listar_busquedas. Por cada producto de Mercado Libre hay opiniones de quienes lo compraron (ids que empiezan
con "o") y preguntas de quienes dudan (ids que empiezan con "p"): son los votos con las manos. Lo que hoy se
ofrece en cada búsqueda, con precio, «+N vendidos» y reseñas, son los votos con los pies. Podés consultar
1688 y el tipo de cambio. Cada vuelta y cada búsqueda en 1688 cuestan: tenés como
mucho {MAX_VUELTAS} vueltas y {MAX_FOTOS_1688} fotos en 1688.
</fuentes>"""


def bloque(texto: str, etiqueta: str) -> str:
    m = re.search(rf"<{etiqueta}>.*?</{etiqueta}>", texto, re.S)
    if not m:
        raise ValueError(f"{PROMPT_ONE_SHOT.name} no tiene <{etiqueta}>")
    return m.group(0)


def instrucciones() -> str:
    """El objetivo, el proceso y la salida del One-Shot, tal cual (de_una.md), con las fuentes cambiadas: en vez de
    los datos en el prompt, las herramientas. Así lo único que cambia entre los dos brazos es quién trae los datos."""
    one_shot = PROMPT_ONE_SHOT.read_text(encoding="utf-8")
    salida = bloque(one_shot, "salida").replace("Devolvé solo las hipótesis", "Entregá con la herramienta `entregar` solo las hipótesis")
    return "\n\n".join([bloque(one_shot, "objetivo"), HERRAMIENTAS_Y_FUENTES, bloque(one_shot, "proceso"), salida])


def errores_de_entrega(hipotesis) -> list[str]:
    """El verificador, un guardrail en código como los del Workflow: lo que se entrega tiene que poder medirse con
    los filtros. No juzga si la idea es buena: eso lo miden los filtros con datos, igual para los tres brazos. Una
    lista vacía vale."""
    if not isinstance(hipotesis, list):
        return ["`hipotesis` tiene que ser una lista"]
    errores, busquedas = [], {}
    for n, h in enumerate(hipotesis, 1):
        if not isinstance(h, dict):
            errores.append(f"hipótesis {n}: no es un objeto")
            continue
        busqueda = " ".join(str(h.get("busqueda_ml") or "").lower().split())
        if busqueda and busqueda in busquedas:          # los filtros miden cada producto por su búsqueda: sería contar dos veces lo mismo
            errores.append(f"hipótesis {n}: repite la búsqueda de Mercado Libre de la hipótesis {busquedas[busqueda]} "
                           "(«{}»); para los filtros es el mismo producto: dejá una".format(h["busqueda_ml"]))
        busquedas.setdefault(busqueda, n)
        faltan = [c for c in NECESARIOS if not str(h.get(c, "")).strip()]
        if faltan:
            errores.append(f"hipótesis {n}: faltan {', '.join(faltan)}")
        if h.get("regimen") not in REGIMENES:
            errores.append(f"hipótesis {n}: regimen tiene que ser uno de {', '.join(REGIMENES)}")
        if not CHINO.search(str(h.get("busqueda_1688") or "")):
            errores.append(f"hipótesis {n}: busqueda_1688 tiene que estar en chino simplificado")
        if not all(isinstance(h.get(c), (int, float)) and h[c] > 0 for c in ("largo_cm", "ancho_cm", "alto_cm")):
            errores.append(f"hipótesis {n}: largo_cm, ancho_cm y alto_cm tienen que ser números positivos")
    return errores


class Rechazo(Exception):
    """Una llamada que el código no acepta: vuelve al modelo como error y la corrida sigue."""


class Herramientas:
    """Lo que el agente puede hacer, sobre funciones del programa. `buscar` es proveedores.buscar (se inyecta
    para probar sin Apify); `cambio`, el tipo de cambio de la partición."""

    def __init__(self, particion: str, ml: dict, cambio: dict | None, buscar=None, resenas: dict | None = None):
        from harness import proveedores as P
        self.particion, self.ml, self.cambio, self.resenas = particion, ml, cambio, resenas or {}
        self.buscar, self.oferta = buscar or P.buscar, P.oferta
        self.productos = productos(particion)
        self.fotos_usadas, self.en_1688, self.entregado = 0, {}, None

    def despachar(self, nombre: str, argumentos: str) -> tuple[str, bool]:
        """(lo que ve el modelo, si es un error). Un error no corta la corrida: el modelo lo ve y corrige."""
        try:
            args = json.loads(argumentos or "{}")
            if not isinstance(args, dict):
                raise Rechazo("los argumentos tienen que ser un objeto JSON")
            if nombre not in {e["function"]["name"] for e in ESQUEMAS}:
                raise Rechazo(f"no existe la herramienta {nombre}")
            return json.dumps(getattr(self, nombre)(**args), ensure_ascii=False), False
        except json.JSONDecodeError as e:
            return f"RECHAZADO: los argumentos no son JSON válido ({e})", True
        except TypeError as e:                       # faltan argumentos o sobran
            return f"RECHAZADO: argumentos inválidos ({e})", True
        except Rechazo as e:
            return f"RECHAZADO: {e}", True

    def leer_skill(self, nombre: str):
        if nombre not in SKILLS:
            raise Rechazo(f"no existe el skill {nombre}; hay {', '.join(SKILLS)}")
        return (RAIZ / f"skills/{nombre}/SKILL.md").read_text(encoding="utf-8")

    def listar_busquedas(self):
        por_busqueda = {}
        for pid, p in self.productos.items():
            por_busqueda.setdefault(p["busqueda"], []).append(
                {"id": pid, "titulo": p["titulo"], "precio": p["precio"], "vendidos": p["vendidos"], "voces": len(voces_a_leer(p))})
        lista = [{"busqueda": b, "capturada": b in self.ml, "con_foto": self._con_foto(b), "productos": ps}
                 for b, ps in por_busqueda.items()]
        if S.corrida() > 1:                          # repeticiones: lo mismo en otro orden, como el One-Shot (harness/semillas.py)
            lista = S.azar("react").sample(lista, len(lista))
        return lista

    def leer_voces(self, producto: str):
        if producto not in self.productos:
            raise Rechazo(f"no hay un producto ancla {producto}; los ids salen de listar_busquedas")
        return {f"{producto}.{i}": t for i, t in voces_a_leer(self.productos[producto]).items()}

    def _captura(self, busqueda: str) -> dict:
        captura = self.ml.get(busqueda)
        if captura is None or captura.get("error"):
            raise Rechazo(f"«{busqueda}» no está capturada; podés proponerla igual: se captura después de la corrida")
        return captura

    def _con_foto(self, busqueda: str) -> bool:
        captura = self.ml.get(busqueda)
        return bool(captura and not captura.get("error") and C.fotos_de(C.lideres(captura)))

    def ver_busqueda_ml(self, busqueda: str):
        pubs = self._captura(busqueda).get("publicaciones", [])[:PUBLICACIONES_QUE_VE]
        return [{"titulo": x["titulo"], "precio": x.get("precio"), "vendidos": x.get("vendidos", 0),
                 "compra_internacional": bool(x.get("internacional")), "resenas": self.resenas.get(x.get("url"))}
                for x in pubs if x.get("titulo")]

    def buscar_1688(self, busqueda: str):
        if busqueda in self.en_1688:
            return self.en_1688[busqueda]
        fotos = C.fotos_de(C.lideres(self._captura(busqueda)))
        if not fotos:
            raise Rechazo(f"los líderes de «{busqueda}» no tienen foto; ninguna búsqueda con con_foto=false se puede "
                          "buscar en 1688 durante la corrida: la verificación en 1688 se hace después, como en el Workflow")
        if self.fotos_usadas + len(fotos) > MAX_FOTOS_1688:
            raise Rechazo(f"se terminaron las fotos para 1688 ({self.fotos_usadas} de {MAX_FOTOS_1688})")
        self.fotos_usadas += len(fotos)
        ofertas = [self.oferta(f) for f in self.buscar(fotos) if f.get("priceMin") or f.get("price")]
        self.en_1688[busqueda] = [{k: o[k] for k in ("titulo", "precio_cny", "precio_max_cny", "pedido_minimo", "escalones",
                                                      "peso_kg", "vendidos", "proveedor")} for o in ofertas[:OFERTAS_QUE_VE]]
        return self.en_1688[busqueda]

    def tipo_de_cambio(self):
        if not self.cambio:
            raise Rechazo("no hay tipo de cambio guardado para esta partición")
        return {k: self.cambio[k] for k in ("cny_por_usd", "ars_por_usd")}

    def entregar(self, hipotesis):
        errores = errores_de_entrega(hipotesis)
        if errores:
            raise Rechazo("el verificador rechazó la entrega; corregí y volvé a entregar:\n- " + "\n- ".join(errores))
        self.entregado = hipotesis
        return "entregado"


def correr(cliente, h: Herramientas, traza: list, trayectoria: list) -> dict:
    """El bucle: razonar, pedir herramientas, observar, hasta que entrega o se termina un tope. `traza` y
    `trayectoria` se llenan a medida que avanza, así una corrida que se cae deja lo que hizo."""
    mensajes = [{"role": "system", "content": instrucciones()}, {"role": "user", "content": "Empezá."}]
    aviso_en = None
    for vuelta in range(1, MAX_VUELTAS + VUELTAS_PARA_ENTREGAR + 1):
        inicio = time.time()
        r = cliente.messages.create(model=cliente.modelo, max_tokens=MAX_TOKENS_POR_VUELTA, messages=mensajes, pensar=True, herramientas=ESQUEMAS)
        traza.append({"paso": "react", "intento": vuelta, "segundos": round(time.time() - inicio, 2), "errores": {}, "corte": r.stop_reason,
                      "tokens": {"entrada": r.usage.input_tokens, "salida": r.usage.output_tokens, "cache": getattr(r.usage, "cache_tokens", 0)}})
        if r.stop_reason == "length":
            raise RespuestaCortada(f"react, vuelta {vuelta}: el modelo usó los {MAX_TOKENS_POR_VUELTA} tokens de salida sin terminar")
        mensajes.append(r.mensaje)
        for ll in r.llamadas:
            resultado, error = h.despachar(ll.nombre, ll.argumentos)
            trayectoria.append({"vuelta": vuelta, "herramienta": ll.nombre, "argumentos": ll.argumentos, "error": error, "resultado": resultado})
            mensajes.append({"role": "tool", "tool_call_id": ll.id, "content": resultado})
        if h.entregado is not None:
            return {"termino": "entregó", "vueltas": vuelta, "trayectoria": trayectoria}
        if aviso_en is not None and vuelta - aviso_en >= VUELTAS_PARA_ENTREGAR:
            return {"termino": "tope sin entregar", "vueltas": vuelta, "trayectoria": trayectoria}
        if aviso_en is None and (vuelta >= MAX_VUELTAS or costo(traza, cliente.modelo)["usd"] >= MAX_USD_LLM
                                 or r.usage.input_tokens >= MAX_TOKENS_DE_CONTEXTO):
            aviso_en = vuelta
            mensajes.append({"role": "user", "content": "Se terminó el presupuesto de la corrida. Llamá ahora a `entregar` con lo que tengas."})
        elif not r.llamadas:
            mensajes.append({"role": "user", "content": "Seguí llamando a herramientas; para terminar, llamá a `entregar`."})
    return {"termino": "tope sin entregar", "vueltas": vuelta, "trayectoria": trayectoria}


def react(cliente, particion: str, h: Herramientas) -> dict:
    """La corrida entera. Si se cae a mitad (la API falla, se corta una respuesta), se guarda igual lo que hizo y lo
    que gastó, con `termino` = el error: el gasto ya ocurrió y la trayectoria dice dónde falló. Cuenta como 0 hipótesis."""
    traza, trayectoria = [], []
    try:
        fin = correr(cliente, h, traza, trayectoria)
    except Exception as e:                              # noqa: BLE001 — cualquier falla deja su registro
        fin = {"termino": f"error: {type(e).__name__}: {str(e)[:500]}", "vueltas": len(traza), "trayectoria": trayectoria}
        h.entregado = None
    hipotesis = h.entregado or []
    from harness import proveedores as P
    return {"version": "react_1", "particion": f"{particion}_react{S.sufijo()}", "corrida": S.corrida(), "semilla": S.semilla("react", S.corrida()),
            "quien": cliente.modelo, "costo": costos({cliente.modelo: traza}), "apify_usd": round(sum(P.COSTOS), 4),
            "fotos_1688": h.fotos_usadas, "termino": fin["termino"], "vueltas": fin["vueltas"],
            "hipotesis_entregadas": len(hipotesis), "segmentos": al_formato_del_programa(hipotesis, prefijo="R"),
            "trayectoria": fin["trayectoria"]}


def main():
    particion = sys.argv[1] if len(sys.argv) > 1 else "escala_dev"
    if particion == "escala_test" and not PRERREGISTRO_DE_TEST.exists():
        sys.exit(f"test se corre una sola vez y con prerregistro: falta {PRERREGISTRO_DE_TEST}")
    h = Herramientas(particion, C.capturas("captura_ml_*.json"), C.cambios(particion), resenas=C.resenas_capturadas())
    salida = react(cliente_llm(), particion, h)
    destino = RAIZ / DESTINO.format(particion=particion, sufijo=S.sufijo())
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{destino.relative_to(RAIZ)}: {salida['termino']} en {salida['vueltas']} vueltas, {salida['costo']}, "
          f"Apify USD {salida['apify_usd']}, {salida['hipotesis_entregadas']} hipótesis entregadas, {len(salida['segmentos'])} medibles")


if __name__ == "__main__":
    main()
