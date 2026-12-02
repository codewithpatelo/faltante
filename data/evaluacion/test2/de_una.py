"""Baseline de la corrida de test: el modelo con un solo prompt (de_una.md), en una sola llamada.

Es el mismo modelo que usa el programa (DeepSeek Flash, razonando), con el mismo objetivo, los
mismos datos que lee el programa (las voces que lee el paso A y lo que se ofrece en cada búsqueda),
el proceso del programa descripto en el prompt y la misma salida. Lo único que cambia es que lo
resuelve de una, sin pasos separados ni guardrails; las ofertas de 1688 y las reseñas, que el
programa consulta para cada propuesta, las estima. Lo que responde es su
resultado final; después se mide con los mismos datos que al programa (harness/converger.py).

Guarda data/serendipia/emprender_<particion>_de_una.json con la forma que lee harness/converger.py,
y la respuesta tal cual en data/evaluacion/test2/de_una_respuesta_<particion>.json.

    DEEPSEEK_API_KEY=... python data/evaluacion/test2/de_una.py escala_test
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent.parent.parent))
from harness.converger import capturas  # noqa: E402
from harness.emprender import REGIMENES  # noqa: E402
from harness.modelo import MAX_TOKENS_DE_SALIDA, _json, clientes, costos  # noqa: E402
from harness.personas import voces_a_leer  # noqa: E402
from harness.voces import RAIZ, productos  # noqa: E402
from harness import semillas as S  # noqa: E402

PUBLICACIONES_QUE_VE = 30       # de cada búsqueda, como ve el programa el mercado
NECESARIOS = ("grupo", "quiere", "problema", "producto", "como", "busqueda_ml")


def datos(particion: str) -> str:
    """Todo lo que lee el programa, por búsqueda: lo que se ofrece y, de cada producto ancla, sus voces."""
    ps, mercado, por_busqueda = productos(particion), capturas("captura_ml_*.json"), {}
    for pid, p in ps.items():
        por_busqueda.setdefault(p["busqueda"], []).append((pid, p))
    bloques = []
    for busqueda, lista in por_busqueda.items():
        pubs = (mercado.get(busqueda) or {}).get("publicaciones", [])[:PUBLICACIONES_QUE_VE]
        oferta = "\n".join(f"- {x['titulo']} | ${x.get('precio') or '?'} | +{x.get('vendidos', 0)} vendidos"
                           f"{' | Compra Internacional' if x.get('internacional') else ''}" for x in pubs if x.get("titulo"))
        partes = [f'<busqueda nombre="{busqueda}">\n<se_ofrece>\n{oferta}\n</se_ofrece>']
        for pid, p in lista:
            voces = "\n".join(f"[{pid}.{i}] {t}" for i, t in voces_a_leer(p).items())
            partes.append(f'<producto id="{pid}" titulo="{p["titulo"]}" precio="{p["precio"]}" vendidos="+{p["vendidos"]}">\n{voces}\n</producto>')
        bloques.append("\n".join(partes) + "\n</busqueda>")
    if S.corrida() > 1:                 # repeticiones: los mismos datos, en otro orden (harness/semillas.py)
        bloques = S.azar("de_una").sample(bloques, len(bloques))
    return "<datos>\n" + "\n".join(bloques) + "\n</datos>"


def al_formato_del_programa(hipotesis: list, particion: str) -> list[dict]:
    segmentos = []
    for n, h in enumerate(hipotesis, 1):
        if not isinstance(h, dict) or not all(str(h.get(c, "")).strip() for c in NECESARIOS):
            continue                                 # sin estos campos no se puede medir: cuenta como no entregada
        medidas = {c: h[c] if isinstance(h.get(c), (int, float)) and h[c] > 0 else 20 for c in ("largo_cm", "ancho_cm", "alto_cm")}
        regimen = h.get("regimen") if h.get("regimen") in REGIMENES else "libre"
        segmentos.append({"id": f"U{n:03d}", "comparten": True, "personas_del_grupo": None, "grupo": h["grupo"], "quiere": h["quiere"],
                          "problema": h["problema"], "lienzo_del_modelo": h.get("lienzo"), "lo_que_estimo": {
                              k: h.get(k) for k in ("unidades_del_primer_lote", "precio_en_ml_ars", "costo_puesto_ars",
                                                    "ganancia_esperada_del_lote_ars", "riesgos", "hipotesis")},
                          "productos": [{"id": f"U{n:03d}.P1", "producto": h["producto"], "como": h["como"], "busqueda_ml": h["busqueda_ml"],
                                         "busqueda_1688": h.get("busqueda_1688"), **medidas,
                                         "restriccion": {"regimen": regimen, "organismo": h.get("organismo"), "por_que": None}}]})
    return segmentos


if __name__ == "__main__":
    particion = sys.argv[1] if len(sys.argv) > 1 else "escala_test"
    cliente = clientes()[0]
    prompt = datos(particion) + "\n\n" + (AQUI / "de_una.md").read_text(encoding="utf-8")       # los datos arriba, el pedido al final
    inicio = time.time()
    r = cliente.messages.create(model=cliente.modelo, max_tokens=MAX_TOKENS_DE_SALIDA, messages=[{"role": "user", "content": prompt}], pensar=True)
    texto = r.content[0].text
    traza = [{"paso": "de_una", "intento": 0, "segundos": round(time.time() - inicio, 2), "errores": {},
              "tokens": {"entrada": r.usage.input_tokens, "salida": r.usage.output_tokens}}]
    (AQUI / f"de_una_respuesta_{particion}{S.sufijo()}.json").write_text(json.dumps({"caracteres_del_prompt": len(prompt), "respuesta": texto}, ensure_ascii=False, indent=1), encoding="utf-8")
    hipotesis = _json(texto).get("hipotesis") or []
    segmentos = al_formato_del_programa(hipotesis, particion)
    salida = {"version": "de_una_3", "particion": f"{particion}_de_una{S.sufijo()}", "corrida": S.corrida(), "semilla": S.semilla("de_una", S.corrida()), "quien": cliente.modelo, "costo": costos({cliente.modelo: traza}),
              "hipotesis_entregadas": len(hipotesis), "segmentos": segmentos}
    destino = RAIZ / f"data/serendipia/emprender_{particion}_de_una{S.sufijo()}.json"
    destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{destino.name}: {salida['costo']}, {len(hipotesis)} hipótesis entregadas, {len(segmentos)} medibles")
