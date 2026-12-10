"""El cálculo del resultado de test del ReAct (data/evaluacion/test3/resultado.py), con valores inventados:
la prueba bilateral ve diferencias en los dos sentidos y no en grupos iguales, y Holm corta donde debe."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data/evaluacion/test3"))
import resultado as T  # noqa: E402


@pytest.fixture(autouse=True)
def rapido(monkeypatch):
    monkeypatch.setattr(T.R, "PERMUTACIONES", 2000)


def test_la_prueba_bilateral_ve_la_diferencia_en_los_dos_sentidos_y_no_en_grupos_iguales():
    alto, bajo = [900, 800, 950, 870, 910, 880], [0, 10, -20, 5, 0, 15, 0, -5]
    assert T.R.permutacion(alto, bajo, bilateral=True) < 0.01
    assert T.R.permutacion(bajo, alto, bilateral=True) < 0.01        # la unilateral daría ~1 en este sentido
    assert T.R.permutacion(bajo, alto) > 0.9
    assert T.R.permutacion([1, 2, 3, 4], [4, 3, 2, 1], bilateral=True) > 0.9


def test_holm_exige_mas_a_la_primera_y_corta_en_la_primera_que_no_pasa():
    assert T.holm({"a": 0.03, "b": 0.04}) == {"a": False, "b": False}     # 0,03 > 0,05/2: sin Holm las dos pasarían
    assert T.holm({"a": 0.02, "b": 0.04}) == {"a": True, "b": True}
    assert T.holm({"a": 0.001, "b": 0.06}) == {"a": True, "b": False}


def test_compara_contra_cada_brazo_por_separado():
    r = T.comparar([0, 0, 900, 0], {"workflow": [940, 240, 173, 260], "one_shot": [170, 0, 0, 0, -421, -617, 0, 0, 0, 0, -535]})
    assert r["workflow"]["diferencia_de_medias"] == -178.2 and r["one_shot"]["diferencia_de_medias"] == 352.5
    assert set(r["workflow"]) == {"diferencia_de_medias", "p_bilateral", "distinto_con_holm"}
