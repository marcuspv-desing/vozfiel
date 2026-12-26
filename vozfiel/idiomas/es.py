"""Español de México."""

from .base import LIMITE, Idioma

_HASTA_29 = (
    "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince "
    "dieciséis diecisiete dieciocho diecinueve veinte veintiuno veintidós veintitrés veinticuatro "
    "veinticinco veintiséis veintisiete veintiocho veintinueve"
).split()
_DECENAS = "_ _ _ treinta cuarenta cincuenta sesenta setenta ochenta noventa".split()
_CENTENAS = (
    "_ ciento doscientos trescientos cuatrocientos quinientos seiscientos setecientos "
    "ochocientos novecientos"
).split()


def _apocopa(texto: str) -> str:
    """'veintiuno' -> 'veintiún' delante de 'mil' y 'millones'."""
    if texto.endswith("veintiuno"):
        return texto[:-3] + "ún"
    return texto[:-1] if texto.endswith("uno") else texto


def a_palabras(n: int) -> str:
    if not 0 <= n < LIMITE:
        raise ValueError(f"fuera de rango: {n}")
    if n < 30:
        return _HASTA_29[n]
    if n < 100:
        d, u = divmod(n, 10)
        return _DECENAS[d] + (f" y {_HASTA_29[u]}" if u else "")
    if n == 100:
        return "cien"
    if n < 1000:
        c, r = divmod(n, 100)
        return _CENTENAS[c] + (f" {a_palabras(r)}" if r else "")
    if n < 10**6:
        m, r = divmod(n, 1000)
        cabeza = "mil" if m == 1 else f"{_apocopa(a_palabras(m))} mil"
    else:
        m, r = divmod(n, 10**6)
        cabeza = "un millón" if m == 1 else f"{_apocopa(a_palabras(m))} millones"
    return cabeza + (f" {a_palabras(r)}" if r else "")


IDIOMA = Idioma(
    codigo="es",
    a_palabras=a_palabras,
    signos_mixtos=True,
    ambiguos=".,",  # "1,200" es mil doscientos en México y uno coma dos en España o Argentina
    decimal_dicho=("punto", "coma"),
    antes=[
        (r"\b(\d{1,2})[.,]([0-5]\d)(?= de la (?:mañana|tarde|noche)\b)", r"\1:\2"),
        (r"(?<=\ba las )(\d{1,2})[.,]([0-5]\d)\b", r"\1:\2"),
    ],
    por="por", a="a", por_ciento="por ciento", grados="grados", y="y", mas="más",
    monedas={"$": "pesos"},
    centavos="centavos",
    con="con",
    hora=lambda h, m: f"{h} {m}" if m else f"{h} en punto",
    unidades={
        "kg": "kilos", "kgs": "kilos", "g": "gramos", "gr": "gramos", "mg": "miligramos",
        "lb": "libras", "lbs": "libras", "km": "kilómetros", "m": "metros", "cm": "centímetros",
        "mm": "milímetros", "ml": "mililitros", "l": "litros", "min": "minutos", "seg": "segundos",
        "s": "segundos", "h": "horas", "hrs": "horas", "kcal": "kilocalorías",
    },
    equivalentes={
        "un": "uno", "una": "uno", "veintiun": "veintiuno", "veintiuna": "veintiuno",
        "doscientas": "doscientos", "trescientas": "trescientos", "cuatrocientas": "cuatrocientos",
        "quinientas": "quinientos", "seiscientas": "seiscientos", "setecientas": "setecientos",
        "ochocientas": "ochocientos", "novecientas": "novecientos", "kilogramos": "kilos", "kilogramo": "kilo", "u": "o", "e": "y",
    },
    criticas=frozenset({"no", "nunca", "ni", "sin"}),
    no_numericas=frozenset({"y"}),
    conserva="ñ",
    ajena=r"w|k(?!il)|([bdfgjmpqstvxz])\1|sh|th|ph|[bcfghkmpqtv]$",
    # 'descansa' y 'descanza' son iguales al oído en México.
    sonidos=[
        ("ch", "\0"), ("h", ""), ("ll", "y"), ("v", "b"), ("z", "s"), (r"qu(?=[ei])", "k"),
        (r"c(?=[ei])", "s"), ("c", "k"), (r"g(?=[ei])", "j"), (r"n(?=[bp])", "m"),
        (r"([^\Wr])\1", r"\1"), ("\0", "ch"),
    ],
)
