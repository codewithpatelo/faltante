PY ?= python3
PARTICION ?= escala_dev

.PHONY: setup test converger tablero todo limpiar

setup:
	$(PY) -m pip install -r requirements.txt

test:
	$(PY) -m pytest -q tests

# La parte convergente, sin red ni claves: lee lo guardado (lienzos y productos, capturas de
# Mercado Libre y de 1688, juicios y reseñas) y escribe data/serendipia/hipotesis_<particion>.json.
converger:
	$(PY) -m harness.converger $(PARTICION)

# La página con el ranking y el lienzo de propuesta de valor de cada grupo.
tablero: converger
	$(PY) scripts/tablero.py $(PARTICION) tablero_$(PARTICION).html

todo: test tablero

limpiar:
	rm -rf .pytest_cache __pycache__ */__pycache__
