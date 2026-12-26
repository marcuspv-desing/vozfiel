"""Alinea el guion con lo que se oyó y señala dónde escuchar."""

import re
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher

from .normaliza import _PALABRAS_NUM, palabras, sonido

PARECIDO = 0.75
CRITICAS = _PALABRAS_NUM | {"no", "nunca", "ni", "sin"}


@dataclass
class Hallazgo:
    nivel: str  # "error", "duda" o "termino" (el reconocedor no conoce la palabra: hay que escucharla)
    tipo: str  # "falta", "sobra" o "cambia"
    guion: str
    oido: str
    contexto: str
    segundo: float | None = None


@dataclass
class Resultado:
    coincidencia: float
    hallazgos: list[Hallazgo]

    @property
    def errores(self) -> int:
        return sum(h.nivel == "error" for h in self.hallazgos)

    def como_dict(self) -> dict:
        return {
            "coincidencia": self.coincidencia,
            "errores": self.errores,
            "hallazgos": [asdict(h) for h in self.hallazgos],
        }


def _nivel(a: list[str], b: list[str]) -> str:
    # Un número distinto o una negación perdida cambian el mensaje: nunca es solo una duda.
    if set(a) & CRITICAS != set(b) & CRITICAS:
        return "error"
    if not a or not b:
        # Una "y" suelta se le puede ir al reconocedor; una palabra completa, no tanto.
        return "error" if len("".join(a or b)) > 3 else "duda"
    return "duda" if SequenceMatcher(None, sonido("".join(a)), sonido("".join(b)), autojunk=False).ratio() >= PARECIDO else "error"


def _junta(tiempos: list[tuple[str, float]]) -> list[tuple[str, float]]:
    """El reconocedor parte '1.6' en '1' y '.6', y '70%' en '70' y '%'."""
    juntas: list[tuple[str, float]] = []
    for palabra, s in tiempos:
        if juntas and re.match(r"[.,:]\d|%", palabra) and juntas[-1][0][-1:].isdigit():
            juntas[-1] = (juntas[-1][0] + palabra, juntas[-1][1])
        else:
            juntas.append((palabra, s))
    return juntas


def _posiciones(guion: list[str], terminos: list[str]) -> set[int]:
    pos: set[int] = set()
    for termino in terminos:
        t = [c for _, c in palabras(termino)]
        for i in range(len(guion) - len(t) + 1):
            if t and guion[i:i + len(t)] == t:
                pos |= set(range(i, i + len(t)))
    return pos


def comparar(
    guion: str, oido: str, tiempos: list[tuple[str, float]] | None = None, terminos: list[str] | None = None
) -> Resultado:
    """`tiempos` es [(palabra transcrita, segundo)]; `terminos`, palabras que el reconocedor no conoce."""
    g = palabras(guion)
    if tiempos:
        tiempos = _junta(tiempos)
        o = palabras(" ".join(p for p, _ in tiempos))
        segundos: list[float] | None = []
        for palabra, s in tiempos:
            segundos += [s] * len(palabras(palabra))
        if len(segundos) != len(o):
            segundos = None
    else:
        o, segundos = palabras(oido), None
    ga, oa = [c for _, c in g], [c for _, c in o]
    gs, os = [sonido(c) for c in ga], [sonido(c) for c in oa]
    dificiles = _posiciones(ga, terminos or [])
    hallazgos, iguales = [], 0
    for op, i1, i2, j1, j2 in SequenceMatcher(None, gs, os, autojunk=False).get_opcodes():
        # "hip thrust" y "hipthrust" suenan igual: solo cambia el espacio.
        if op == "equal" or "".join(gs[i1:i2]) == "".join(os[j1:j2]):
            iguales += i2 - i1
            continue
        nivel = _nivel(ga[i1:i2], oa[j1:j2])
        normales = [ga[i] for i in range(i1, i2) if i not in dificiles]
        # Un término desconocido confunde también a sus vecinas, pero no debe tapar un número ni un "no".
        if op == "replace" and len(normales) < i2 - i1 and len(normales) <= 2 and not set(normales) & CRITICAS:
            nivel = "termino"
        hallazgos.append(Hallazgo(
            nivel=nivel,
            tipo={"delete": "falta", "insert": "sobra", "replace": "cambia"}[op],
            guion=" ".join(v for v, _ in g[i1:i2]),
            oido=" ".join(v for v, _ in o[j1:j2]),
            contexto=" ".join(v for v, _ in g[max(0, i1 - 3):i2 + 3]),
            segundo=segundos[min(j1, len(segundos) - 1)] if segundos else None,
        ))
    total = len(ga) or 1
    return Resultado(round(iguales / total, 3) if ga else float(not oa), hallazgos)
