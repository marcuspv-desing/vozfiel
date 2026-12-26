"""Avisa, antes de generar la voz, qué partes del guion suelen leerse mal."""

import re

from .normaliza import _NUM, UNIDADES, hablado

_unidades = "|".join(sorted(UNIDADES, key=len, reverse=True))
REGLAS = [
    ("series", r"\d+\s*[x×]\s*\d+", "puede leerse «equis»"),
    ("rango", r"\d+\s*[-–]\s*\d+", "puede leerse «menos» o «guion»"),
    ("ambiguo", r"\b\d{1,3}\.\d{3}\b", "no se sabe si es decimal o miles: escríbelo con palabras"),
    ("hora", r"\b\d{1,2}:\d{2}\b", "la lectura de la hora varía según la voz"),
    ("dinero", rf"\$\s*{_NUM}", "puede leerse «dólares»"),
    ("unidad", rf"{_NUM}\s*(?:{_unidades})\b", "la abreviatura puede deletrearse"),
    ("porcentaje", rf"{_NUM}\s*%", "escríbelo con palabras para asegurar la lectura"),
    ("enlace", r"(?:https?://|www\.|@)\S+", "se deletrea o se lee con símbolos"),
    ("sigla", r"\b(?=[A-Z0-9ÑÁÉÍÓÚ]*[A-ZÑ]{2})[A-Z0-9ÑÁÉÍÓÚ]{2,5}\b", "decide si se deletrea o se lee como palabra"),
]


def riesgos(guion: str) -> list[dict]:
    # Un guion todo en mayúsculas no está lleno de siglas.
    mayusculas = guion.isupper() and len(guion.split()) > 2
    salida, ocupado = [], set()
    for tipo, patron, motivo in REGLAS:
        if tipo == "sigla" and mayusculas:
            continue
        for m in re.finditer(patron, guion):
            if ocupado & set(range(*m.span())):
                continue
            ocupado |= set(range(*m.span()))
            sugerencia = None if tipo in {"sigla", "enlace", "ambiguo"} else hablado(m[0])
            salida.append({"pos": m.start(), "tipo": tipo, "texto": m[0], "motivo": motivo, "sugerencia": sugerencia})
    return sorted(salida, key=lambda r: r["pos"])
