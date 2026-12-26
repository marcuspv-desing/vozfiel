"""Números a palabras en español."""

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
LIMITE = 10**9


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
