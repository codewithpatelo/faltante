PY ?= python3

.PHONY: setup test serendipia serendipia-api todo limpiar

setup:
	$(PY) -m pip install -r requirements.txt

test:
	$(PY) -m pytest -q tests

# Pasa por el embudo las propuestas guardadas de las corridas de dev y test (LLM y baselines), sin
# red ni claves, y calcula el resultado de la hipótesis (data/evaluacion/test/resultado_*.json).
serendipia:
	$(PY) -m harness.correr escala_dev_api > /dev/null
	$(PY) -m harness.correr escala_test_api > /dev/null
	$(PY) data/evaluacion/test/resultado.py escala_dev_api
	$(PY) data/evaluacion/test/resultado.py escala_test_api

# Igual, pero las propuestas las hace DeepSeek por la API (requiere DEEPSEEK_API_KEY): lee a cada
# persona (mapa de empatía), agrupa a la gente en segmentos y propone qué traer a cada segmento.
# PARTICION: escala_dev o escala_test. Las búsquedas nuevas que proponga el modelo hay que
# capturarlas con scripts/captura_ml.js para C4 y C5, y volver a correr harness.correr.
PARTICION ?= escala_dev
# Con MODELO_JUEZ (otro proveedor, p. ej. claude-sonnet-5-5): los jueces son de ese modelo para todos los
# métodos (B3 y B4 se vuelven a juzgar sin volver a proponer) y los archivos llevan el sufijo __juez-<modelo>.
SUFIJO = $$($(PY) -c 'import os; from harness.modelo import MODELO, sufijo; print(sufijo(os.environ.get("MODELO_LLM") or MODELO, os.environ.get("MODELO_JUEZ") or None))')
# --reusar: de los segmentos que ya pasaron por el paso B en la corrida guardada (mismos segmentos y juez), reusa sus
# propuestas y su C1, así sus búsquedas ya capturadas siguen valiendo para C4.
serendipia-api:
	$(PY) -m harness.divergente $(PARTICION) --reusar
	if [ -n "$$MODELO_JUEZ" ]; then $(PY) -m harness.directo $(PARTICION) B3 --rejuzgar && $(PY) -m harness.directo $(PARTICION) B4 --rejuzgar; fi
	$(PY) -m harness.correr $(PARTICION)_api$(SUFIJO)

# Todo lo que corre sin red ni claves.
todo: test serendipia

limpiar:
	rm -rf .pytest_cache __pycache__ */__pycache__
