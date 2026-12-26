"""Inglés, con las formas de Estados Unidos."""

from .base import LIMITE, Idioma

_HASTA_19 = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen"
).split()
_DECENAS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
_ORDINALES = {
    "one": "first", "two": "second", "three": "third", "five": "fifth",
    "eight": "eighth", "nine": "ninth", "twelve": "twelfth",
}


def a_palabras(n: int) -> str:
    if not 0 <= n < LIMITE:
        raise ValueError(f"fuera de rango: {n}")
    if n < 20:
        return _HASTA_19[n]
    if n < 100:
        d, u = divmod(n, 10)
        return _DECENAS[d] + (f" {_HASTA_19[u]}" if u else "")
    for valor, nombre in ((10**6, "million"), (1000, "thousand"), (100, "hundred")):
        if n >= valor:
            c, r = divmod(n, valor)
            return f"{a_palabras(c)} {nombre}" + (f" {a_palabras(r)}" if r else "")
    raise AssertionError(n)


def ordinal(n: int) -> str:
    *resto, ultima = a_palabras(n).split()
    ultima = _ORDINALES.get(ultima) or (ultima[:-1] + "ieth" if ultima.endswith("y") else ultima + "th")
    return " ".join([*resto, ultima])


def _hora(h: int, m: int) -> str:
    if m == 0:
        return str(h)
    return f"{h} oh {m}" if m < 10 else f"{h} {m}"


_NUMEROS = "|".join([*_HASTA_19, *_DECENAS[2:]])
IDIOMA = Idioma(
    codigo="en",
    a_palabras=a_palabras,
    decimal_dicho=("point",),
    por="by", a="to", por_ciento="percent", grados="degrees", y="and", mas="plus",
    monedas={"$": "dollars", "£": "pounds", "€": "euros"},
    centavos="cents",
    singular={"feet": "foot", "inches": "inch"},
    hora=_hora,
    unidades={
        "kg": "kilograms", "kgs": "kilograms", "g": "grams", "mg": "milligrams", "lb": "pounds", "lbs": "pounds",
        "oz": "ounces", "km": "kilometers", "m": "meters", "cm": "centimeters", "mm": "millimeters",
        "ft": "feet", "mi": "miles", "mph": "miles per hour", "ml": "milliliters", "l": "liters",
        "min": "minutes", "mins": "minutes", "sec": "seconds", "secs": "seconds", "s": "seconds",
        "h": "hours", "hr": "hours", "hrs": "hours", "kcal": "kilocalories", "gb": "gigabytes", "mb": "megabytes",
    },
    antes=[
        (r"\b(\d{1,3})(?:st|nd|rd|th)\b", lambda m: ordinal(int(m[1]))),
        (r"\b([ap])\.\s?m\b\.?", r"\1m"),
        (r"(?<=\d)([ap]m)\b", r" \1"),
        (r"\b(\d{1,2})\.([0-5]\d)(?= (?:[ap]m|in the (?:morning|afternoon|evening))\b)", r"\1:\2"),
        (r"\bcan(?:'t|not)\b", "can not"), (r"\bwon't\b", "will not"), (r"\bshan't\b", "shall not"),
        (r"n't\b", " not"), (r"'re\b", " are"), (r"'ll\b", " will"), (r"'ve\b", " have"), (r"\bi'm\b", "I am"),
        (r"\blet's\b", "let us"), (r"\b(it|that|what|he|she|there|here|who|where|how)'s\b", r"\1 is"),
        (r"(?<=\w)'(?=\w)", ""),  # coach's = coachs = coaches al oído
    ],
    despues=[
        (r"\ba (?=(?:hundred|thousand|million)\b)", "one "),
        (rf"\b(hundred|thousand|million) and (?=(?:{_NUMEROS})\b)", r"\1 "),
        (r"\bper cent\b", "percent"),
    ],
    equivalentes={
        "their": "there", "too": "to", "weight": "wait", "waist": "waste", "heel": "heal", "okay": "ok",
        "kilos": "kilograms", "kilo": "kilogram", "grey": "gray", "centre": "center", "theatre": "theater",
        "metres": "meters", "metre": "meter", "kilometres": "kilometers", "litres": "liters", "litre": "liter",
        "programme": "program",
    },
    criticas=frozenset({"no", "not", "never", "without", "nor", "none", "nothing"}),
    sonidos=[(r"our$", "or"), (r"is(e|es|ed|ing)$", r"iz\1")],
)
