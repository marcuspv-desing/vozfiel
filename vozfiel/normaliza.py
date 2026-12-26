"""Convierte texto escrito en las palabras que deberían oírse."""

import re
import unicodedata

from .numeros import LIMITE, a_palabras

UNIDADES = {
    "kg": "kilos", "kgs": "kilos", "g": "gramos", "gr": "gramos", "mg": "miligramos",
    "lb": "libras", "lbs": "libras", "km": "kilómetros", "m": "metros", "cm": "centímetros",
    "mm": "milímetros", "ml": "mililitros", "l": "litros", "min": "minutos", "seg": "segundos",
    "s": "segundos", "h": "horas", "hrs": "horas", "kcal": "kilocalorías",
}
# Formas que un reconocedor de voz escribe indistintamente.
EQUIVALENTES = {
    "un": "uno", "una": "uno", "veintiun": "veintiuno", "veintiuna": "veintiuno",
    "kilogramos": "kilos", "kilogramo": "kilo", "u": "o", "e": "y",
}
_NUM = r"\d+(?:,\d{3})*(?:\.\d+)?"
_PALABRAS_NUM = {
    sin
    for n in [*range(0, 101), *range(200, 1000, 100), 1000]
    for sin in unicodedata.normalize("NFD", a_palabras(n)).encode("ascii", "ignore").decode().split()
    if sin != "y"
}


def _numero(texto: str) -> str:
    entero, _, decimal = texto.replace(",", "").partition(".")
    if int(entero) >= LIMITE:
        return " ".join(a_palabras(int(d)) for d in entero)
    salida = a_palabras(int(entero))
    if decimal:
        ceros = len(decimal) - len(decimal.lstrip("0"))
        resto = decimal[ceros:]
        partes = ["cero"] * ceros
        if resto:
            partes += [a_palabras(int(resto))] if len(resto) < 3 else [a_palabras(int(d)) for d in resto]
        salida += " punto " + " ".join(partes)
    return salida


def hablado(texto: str) -> str:
    """'3x12 al 70%' -> 'tres por doce al setenta por ciento'."""
    t = unicodedata.normalize("NFC", texto)
    t = re.sub(rf"\$\s*({_NUM})(?:\s*pesos\b)?", r"\1 pesos", t)
    t = re.sub(r"(?<=\d)\s*[x×]\s*(?=\d)", " por ", t, flags=re.I)
    t = re.sub(r"(?<=\d)\s*[-–]\s*(?=\d)", " a ", t)
    t = re.sub(r"\b(\d{1,2}):(\d{2})\b", lambda m: f"{int(m[1])} " + ("en punto" if m[2] == "00" else m[2]), t)
    t = re.sub(r"(?<=\d)\s*%", " por ciento", t)
    unidades = "|".join(sorted(UNIDADES, key=len, reverse=True))
    t = re.sub(rf"(?<=\d)\s*({unidades})\b(?!/)", lambda m: " " + UNIDADES[m[1].lower()], t, flags=re.I)
    t = re.sub(_NUM, lambda m: f" {_numero(m[0])} ", t)
    t = t.replace("&", " y ").replace("+", " más ")
    return re.sub(r"\s+", " ", t).strip()


def _plano(palabra: str) -> str:
    """Quita tildes pero conserva la ñ: 'año' y 'ano' no suenan igual."""
    palabra = palabra.lower().replace("ñ", "\0")
    palabra = "".join(c for c in unicodedata.normalize("NFD", palabra) if not unicodedata.combining(c))
    return palabra.replace("\0", "ñ")


def sonido(palabra: str) -> str:
    """Clave de cómo suena en México: 'descansa' y 'descanza' son iguales al oído."""
    p = palabra.replace("ch", "\0").replace("h", "").replace("ll", "y").replace("v", "b").replace("z", "s")
    p = re.sub(r"qu(?=[ei])", "k", p)
    p = re.sub(r"c(?=[ei])", "s", p).replace("c", "k")
    p = re.sub(r"g(?=[ei])", "j", p)
    p = re.sub(r"n(?=[bp])", "m", p)
    return re.sub(r"([^\Wr])\1", r"\1", p).replace("\0", "ch")


def palabras(texto: str) -> list[tuple[str, str]]:
    """Pares (como se muestra, como se compara)."""
    vistas = re.findall(r"[^\W_]+", hablado(texto))
    pares = [(v, EQUIVALENTES.get(_plano(v), _plano(v))) for v in vistas]
    for i in range(1, len(pares) - 1):
        if pares[i][1] == "coma" and pares[i - 1][1] in _PALABRAS_NUM and pares[i + 1][1] in _PALABRAS_NUM:
            pares[i] = (pares[i][0], "punto")
    return pares
