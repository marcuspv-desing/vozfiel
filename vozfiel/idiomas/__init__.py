"""Idiomas con reglas propias. Para agregar uno, copia `pt.py` y añádelo a `CON_REGLAS`."""

import re
from functools import lru_cache

from . import en, es, pt
from .base import Idioma

CON_REGLAS = {m.IDIOMA.codigo: m.IDIOMA for m in (es, en, pt)}
# No separan las palabras con espacios: comparar por palabras no sirve.
SIN_ESPACIOS = {"zh", "yue", "ja", "th", "lo", "km", "my", "bo"}


@lru_cache
def idioma(codigo: str) -> Idioma:
    codigo = codigo.lower().replace("_", "-").split("-")[0]
    if codigo in SIN_ESPACIOS or not re.fullmatch(r"[a-z]{2,3}", codigo):
        raise ValueError(f"idioma no admitido: {codigo}")
    return CON_REGLAS.get(codigo) or Idioma(codigo)
