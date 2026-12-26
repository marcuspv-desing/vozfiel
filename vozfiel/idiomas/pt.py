"""Portugués de Brasil."""

from .base import LIMITE, Idioma

_HASTA_19 = (
    "zero um dois três quatro cinco seis sete oito nove dez onze doze treze quatorze quinze "
    "dezesseis dezessete dezoito dezenove"
).split()
_DECENAS = "_ _ vinte trinta quarenta cinquenta sessenta setenta oitenta noventa".split()
_CENTENAS = "_ cento duzentos trezentos quatrocentos quinhentos seiscentos setecentos oitocentos novecentos".split()


def a_palabras(n: int) -> str:
    if not 0 <= n < LIMITE:
        raise ValueError(f"fuera de rango: {n}")
    if n < 20:
        return _HASTA_19[n]
    if n < 100:
        d, u = divmod(n, 10)
        return _DECENAS[d] + (f" e {_HASTA_19[u]}" if u else "")
    if n == 100:
        return "cem"
    if n < 1000:
        c, r = divmod(n, 100)
        return _CENTENAS[c] + (f" e {a_palabras(r)}" if r else "")
    if n < 10**6:
        m, r = divmod(n, 1000)
        cabeza = "mil" if m == 1 else f"{a_palabras(m)} mil"
    else:
        m, r = divmod(n, 10**6)
        cabeza = "um milhão" if m == 1 else f"{a_palabras(m)} milhões"
    if not r:
        return cabeza
    # "mil e cem", "dois mil e vinte", pero "mil duzentos e trinta".
    return cabeza + (" e " if r < 100 or (r < 1000 and r % 100 == 0) else " ") + a_palabras(r)


def _hora(h: int, m: int) -> str:
    return f"{h} e {m}" if m else f"{h} {'hora' if h == 1 else 'horas'}"


_NUMEROS = "|".join([*_HASTA_19, "uma", "duas", *_DECENAS[2:]])
IDIOMA = Idioma(
    codigo="pt",
    a_palabras=a_palabras,
    decimal=",",
    signos_mixtos=True,
    decimal_dicho=("vírgula", "ponto"),
    por="por", a="a", por_ciento="por cento", grados="graus", y="e", mas="mais",
    monedas={"R$": "reais", "US$": "dólares", "$": "dólares", "€": "euros"},
    centavos="centavos",
    singular={"reais": "real", "dólares": "dólar"},
    hora=_hora,
    unidades={
        "kg": "quilos", "kgs": "quilos", "g": "gramas", "mg": "miligramas", "lb": "libras", "lbs": "libras",
        "km": "quilômetros", "m": "metros", "cm": "centímetros", "mm": "milímetros", "ml": "mililitros",
        "l": "litros", "min": "minutos", "seg": "segundos", "s": "segundos", "h": "horas", "hrs": "horas",
        "kcal": "quilocalorias",
    },
    antes=[(r"\b(\d{1,2})\s?h\s?(\d{2})\b", r"\1:\2")],
    # "sete horas e trinta" y "sete e trinta" se escriben igual: 7h30.
    despues=[(rf"\b({_NUMEROS}) horas e (?=(?:{_NUMEROS})\b)", r"\1 e ")],
    equivalentes={
        "é": "é",  # "é" y "e" son palabras distintas y suenan distinto
        "uma": "um", "duas": "dois", "catorze": "quatorze", "dezasseis": "dezesseis",
        "dezassete": "dezessete", "dezanove": "dezenove", "quilogramas": "quilos", "quilograma": "quilo",
        "duzentas": "duzentos", "trezentas": "trezentos", "quatrocentas": "quatrocentos",
        "quinhentas": "quinhentos", "seiscentas": "seiscentos", "setecentas": "setecentos",
        "oitocentas": "oitocentos", "novecentas": "novecentos", "pra": "para",
    },
    criticas=frozenset({"nao", "nunca", "nem", "sem", "jamais", "nenhum", "nenhuma"}),
    no_numericas=frozenset({"e"}),
    conserva="ç",
    ajena=r"w|k|y|([bdfgjlmnpqtvxz])\1|sh|th|ph|[bcdfghkpqtv]$",
    sonidos=[
        (r"(?<=[aeiou])s(?=[aeiou])", "z"), ("ss", "s"), ("ç", "s"), (r"sc(?=[ei])", "s"),
        ("ch", "x"), (r"(?<![ln])h", ""), (r"qu(?=[ei])", "k"), (r"c(?=[ei])", "s"), ("c", "k"),
        (r"g(?=[ei])", "j"), (r"n(?=[bp])", "m"), (r"z\b", "s"),
    ],
)
