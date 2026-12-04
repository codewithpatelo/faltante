"""Semillas de las repeticiones de test (data/evaluacion/test2/PRERREGISTRO.md, «Repeticiones»).

La semilla madre son los primeros 8 bytes del SHA-256 del prerregistro hasta antes de ese título, tal
como quedó en el commit PLAN (antes de correr), así queda atada al plan escrito antes de correr. La de cada corrida sale del SHA-256 de «madre:brazo:corrida»:
reproducible, y distinta e independiente para cada brazo y corrida sin elegir números a mano.
"""

from __future__ import annotations

import hashlib
import os
import random
from pathlib import Path

PRERREGISTRO = Path(__file__).resolve().parent.parent / "data/evaluacion/test2/PRERREGISTRO.md"
TITULO = "## Repeticiones para el test estadístico"
SEMILLA_MADRE = 8917747434786423361
PLAN = "5e0f55c"   # el commit que fijó el plan de repeticiones, antes de correrlas


def _8_bytes(texto: str) -> int:
    return int.from_bytes(hashlib.sha256(texto.encode("utf-8")).digest()[:8], "big")


def madre_del_prerregistro(texto: str | None = None) -> int:
    texto = PRERREGISTRO.read_text(encoding="utf-8") if texto is None else texto
    return _8_bytes(texto[:texto.index(TITULO)])


def semilla(brazo: str, corrida: int) -> int:
    return _8_bytes(f"{SEMILLA_MADRE}:{brazo}:{corrida}")


def corrida() -> int:
    """Número de corrida (variable de entorno CORRIDA); la 1 es la del 2/12."""
    return int(os.environ.get("CORRIDA") or 1)


def sufijo() -> str:
    return "" if corrida() == 1 else f"_r{corrida()}"


def azar(brazo: str, *mas) -> random.Random:
    """Generador para un brazo, una corrida y, si hace falta, un elemento (p. ej. un grupo)."""
    return random.Random(f"{semilla(brazo, corrida())}:" + ":".join(map(str, mas)))
