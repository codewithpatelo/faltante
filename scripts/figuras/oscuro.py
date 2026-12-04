"""Versión en tema oscuro de un diagrama de docs/ (para las diapositivas): cambia cada color claro u
oscuro por su par del tema oscuro de la presentación. Escribe <nombre>_oscuro.svg al lado.

    python scripts/figuras/oscuro.py docs/arquitectura.svg docs/lienzo_ejemplo.svg docs/variantes.svg
"""
import re
import sys
from pathlib import Path

FONDO, TEXTO = "#111933", "#ECEFF7"
PARES = {
    # fondos
    "#fff": FONDO, "#ffffff": FONDO, "#fafafa": FONDO, "#fcfcfa": "#0F1528",
    "#eef0f3": "#1E2433", "#e6edfd": "#14214A", "#f1e8fd": "#241A42", "#fdeedd": "#35210F", "#fff8e6": "#2C2710",
    # texto y líneas
    "#1d1c1a": TEXTO, "#222": TEXTO, "#333": TEXTO, "#444": "#C4CBE0", "#555": "#8C97B6", "#666": "#8C97B6",
    "#4b5563": "#A9B4CC", "#9ca3af": "#6B7799",
    # colores de cada tipo de pieza
    "#1d4ed8": "#7FA6FF", "#6d28d9": "#C4A8FF", "#b45309": "#FFB07A", "#8a6a00": "#E8C55A",
    "#b3261e": "#FF7A6E", "#1a7f4b": "#4ADE80", "#1f7a4d": "#4ADE80", "#c98a00": "#F2C14E",
}


def oscurecer(svg: str) -> str:
    svg = re.sub(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", lambda m: PARES.get(m.group(0).lower(), m.group(0)), svg)
    raiz = re.search(r"<svg\b[^>]*>", svg).group(0)
    if " fill=" not in raiz:                       # el texto sin color propio hereda el de la raíz
        svg = svg.replace(raiz, raiz[:-1] + f' fill="{TEXTO}">', 1)
    return svg


if __name__ == "__main__":
    for nombre in sys.argv[1:]:
        f = Path(nombre)
        f.with_name(f.stem + "_oscuro.svg").write_text(oscurecer(f.read_text(encoding="utf-8")), encoding="utf-8")
