"""Control de la prueba de MiroFish: la misma pregunta, en una sola llamada a un LLM sin simulación.

Cada caso (pares.json) da a un grupo real, lo que dice su gente y dos publicaciones de Mercado Libre
que compiten, una que vendió 5.000 o más y otra que vendió 50 o menos, sin decir cuál. La respuesta
correcta se conoce: es un dato, no una opinión. El azar acierta la mitad.

    ANTHROPIC_API_KEY=... python data/evaluacion/mirofish/control.py
"""

import json
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent.parent.parent))
from harness.modelo import Claude  # noqa: E402

MODELO = "claude-sonnet-5-5"

if __name__ == "__main__":
    juez, salida = Claude(MODELO), []
    for caso in json.loads((AQUI / "pares.json").read_text(encoding="utf-8")):
        r = juez.create(MODELO, 2000, [{"role": "user", "content": caso["texto"] + ' Respondé SOLO con JSON: {"respuesta": "A", "probabilidad": 70}'}], pensar=False)
        m = re.search(r"\{.*\}", r.content[0].text, re.S)
        d = json.loads(m.group(0)) if m else {}
        salida.append({"n": caso["n"], "respuesta": d.get("respuesta"), "probabilidad": d.get("probabilidad"), "correcta": caso["correcta"]})
        print(salida[-1])
    (AQUI / "control.json").write_text(json.dumps({"modelo": MODELO, "casos": salida}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("aciertos", sum(c["respuesta"] == c["correcta"] for c in salida), "de", len(salida))
