"""Avisa, antes de generar la voz, qué partes del guion suelen leerse mal."""

import re

from .idiomas import idioma as _idioma

# {num}, {unidad}, {moneda} y {ambiguo} dependen del idioma.
REGLAS = [
    ("series", r"\d+\s*[x×]\s*\d+", "la «x» puede leerse como letra"),
    ("rango", r"\d+\s*[-–]\s*\d+", "puede leerse «menos» o «guion»"),
    ("ambiguo", r"\b\d{{1,3}}\{ambiguo}\d{{3}}\b", "no se sabe si es decimal o miles: escríbelo con palabras"),
    ("hora", r"\b\d{{1,2}}:\d{{2}}\b", "la lectura de la hora varía según la voz"),
    ("dinero", r"(?:{moneda})\s*{num}", "la voz puede cambiar la moneda"),
    ("unidad", r"{num}\s*(?:{unidad})\b", "la abreviatura puede deletrearse"),
    ("porcentaje", r"{num}\s*%", "escríbelo con palabras para asegurar la lectura"),
    ("enlace", r"(?:https?://|www\.|@)\S+", "se deletrea o se lee con símbolos"),
    ("sigla", r"\b(?=[A-Z0-9ÑÁÉÍÓÚ]*[A-ZÑ]{{2}})[A-Z0-9ÑÁÉÍÓÚ]{{2,5}}\b", "decide si se deletrea o se lee como palabra"),
]


def riesgos(guion: str, idioma: str = "es") -> list[dict]:
    reglas = _idioma(idioma)
    datos = {
        "num": reglas.patron_numero,
        "unidad": reglas.patron_unidad,
        "moneda": "|".join(map(re.escape, reglas.monedas)) or r"[$€£]",
        "ambiguo": reglas.decimal,
    }
    # Un guion todo en mayúsculas no está lleno de siglas.
    mayusculas = guion.isupper() and len(guion.split()) > 2
    salida, ocupado = [], set()
    for tipo, patron, motivo in REGLAS:
        if tipo == "sigla" and mayusculas:
            continue
        for m in re.finditer(patron.format(**datos), guion):
            if ocupado & set(range(*m.span())):
                continue
            ocupado |= set(range(*m.span()))
            sugerencia = None if not reglas.a_palabras or tipo in {"sigla", "enlace", "ambiguo"} else reglas.hablado(m[0])
            salida.append({"pos": m.start(), "tipo": tipo, "texto": m[0], "motivo": motivo, "sugerencia": sugerencia})
    return sorted(salida, key=lambda r: r["pos"])
