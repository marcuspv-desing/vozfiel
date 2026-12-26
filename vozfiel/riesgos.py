"""Avisa, antes de generar la voz, qué partes del guion suelen leerse mal."""

import re

from .idiomas import idioma as _idioma

# {num}, {unidad}, {moneda} y {ambiguo} dependen del idioma.
REGLAS = [
    ("series", r"\d+\s*[x×]\s*\d+", "la «x» puede leerse como letra"),
    ("rango", r"\d+\s*[-–]\s*\d+", "puede leerse «menos» o «guion»"),
    ("dinero", r"(?:{moneda})\s*{num}", "según el país de la voz cambian la moneda y la lectura de los miles"),
    ("ambiguo", r"\b\d{{1,3}}[{ambiguo}]\d{{3}}\b", "según el país de la voz se lee como miles o como decimal: escríbelo con palabras"),
    ("hora", r"\b\d{{1,2}}:\d{{2}}\b", "la lectura de la hora varía según la voz"),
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
        "ambiguo": reglas.ambiguos or reglas.decimal,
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


def terminos(guion: str, idioma: str = "es") -> list[str]:
    """Siglas, nombres propios y palabras de otro idioma: lo que el reconocedor suele oír mal."""
    ajena = re.compile(_idioma(idioma).ajena, re.I)
    salida: dict[str, str] = {}
    for frase in re.split(r"[.!?¡¿:\n]+", guion):
        if frase.isupper() and len(frase.split()) > 2:
            continue
        racha: list[str] = []
        for i, palabra in enumerate([*re.findall(r"[^\W\d_]+|[,;()]", frase), ""]):
            sigla = len(palabra) > 1 and palabra.isupper()
            nombre = i > 0 and palabra.istitle() and len(palabra) > 2
            if nombre and not sigla:
                racha.append(palabra)  # "Vallarta Strength" es un solo término
                continue
            if racha:
                salida.setdefault(" ".join(racha).lower(), " ".join(racha))
                racha = []
            if sigla or (len(palabra) > 2 and ajena.search(palabra)):
                salida.setdefault(palabra.lower(), palabra)
    return list(salida.values())
