"""Alinea el guion con lo que se oyó y señala dónde escuchar."""

import re
from dataclasses import asdict, dataclass, replace
from difflib import SequenceMatcher

from .idiomas import Idioma, idioma as _idioma

PARECIDO = 0.75


@dataclass
class Hallazgo:
    nivel: str  # "error", "duda" o "termino" (no se puede verificar: hay que escucharlo)
    tipo: str  # "falta", "sobra" o "cambia"
    guion: str
    oido: str
    contexto: str
    segundo: float | None = None
    pos: int = 0  # palabra del guion donde empieza
    largo: int = 0  # cuántas palabras del guion abarca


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


def _nivel(a: list[str], b: list[str], idioma: Idioma) -> str:
    if not idioma.a_palabras and any(c.isdigit() for p in a + b for c in p):
        return "termino"  # sin reglas no se sabe si "60" es "sixty"
    # Un número distinto o una negación perdida cambian el mensaje: nunca es solo una duda.
    if set(a) & idioma.importantes != set(b) & idioma.importantes:
        return "error"
    if not a or not b:
        # Una "y" suelta se le puede ir al reconocedor; una palabra completa, no tanto.
        return "error" if len("".join(a or b)) > 3 else "duda"
    suena_a, suena_b = idioma.sonido("".join(a)), idioma.sonido("".join(b))
    return "duda" if SequenceMatcher(None, suena_a, suena_b, autojunk=False).ratio() >= PARECIDO else "error"


def _junta(tiempos: list[tuple[str, float]]) -> list[tuple[str, float]]:
    """El reconocedor parte '1.6' en '1' y '.6', y '70%' en '70' y '%'."""
    juntas: list[tuple[str, float]] = []
    for palabra, s in tiempos:
        if juntas and re.match(r"[.,:]\d|%", palabra) and juntas[-1][0][-1:].isdigit():
            juntas[-1] = (juntas[-1][0] + palabra, juntas[-1][1])
        else:
            juntas.append((palabra, s))
    return juntas


def _segundos(tiempos: list[tuple[str, float]], oidas: list[str], idioma: Idioma) -> list[float]:
    """Un segundo por cada palabra oída, aunque el texto completo se lea distinto que palabra por palabra."""
    sueltas = [(c, s) for palabra, s in tiempos for _, c in idioma.palabras(palabra)]
    salida: list[float | None] = [None] * len(oidas)
    for i, j, n in SequenceMatcher(None, [c for c, _ in sueltas], oidas, autojunk=False).get_matching_blocks():
        for k in range(n):
            salida[j + k] = sueltas[i + k][1]
    anterior = tiempos[0][1]
    for j, s in enumerate(salida):
        anterior = salida[j] = anterior if s is None else s
    return salida


def _posiciones(guion: list[str], terminos: list[str], idioma: Idioma) -> set[int]:
    pos: set[int] = set()
    for termino in terminos:
        t = [c for _, c in idioma.palabras(termino)]
        for i in range(len(guion) - len(t) + 1):
            if t and guion[i:i + len(t)] == t:
                pos |= set(range(i, i + len(t)))
    return pos


def comparar(
    guion: str,
    oido: str,
    tiempos: list[tuple[str, float]] | None = None,
    terminos: list[str] | None = None,
    idioma: str = "es",
) -> Resultado:
    """`tiempos` es [(palabra transcrita, segundo)]; `terminos`, palabras que el reconocedor no conoce."""
    reglas = _idioma(idioma)
    g = reglas.palabras(guion)
    if tiempos:
        tiempos = _junta(tiempos)
        o = reglas.palabras(" ".join(p for p, _ in tiempos))
        segundos = _segundos(tiempos, [c for _, c in o], reglas)
    else:
        o, segundos = reglas.palabras(oido), None
    ga, oa = [c for _, c in g], [c for _, c in o]
    gs, os = [reglas.sonido(c) for c in ga], [reglas.sonido(c) for c in oa]
    dificiles = _posiciones(ga, terminos or [], reglas)
    hallazgos, iguales = [], 0
    for op, i1, i2, j1, j2 in SequenceMatcher(None, gs, os, autojunk=False).get_opcodes():
        # "hip thrust" y "hipthrust" suenan igual: solo cambia el espacio.
        if op == "equal" or "".join(gs[i1:i2]) == "".join(os[j1:j2]):
            iguales += i2 - i1
            continue
        nivel = _nivel(ga[i1:i2], oa[j1:j2], reglas)
        normales = [ga[i] for i in range(i1, i2) if i not in dificiles]
        # Un término desconocido confunde también a sus vecinas, pero no debe tapar un número ni un "no".
        if op == "replace" and len(normales) < i2 - i1 and len(normales) <= 2 and not set(normales) & reglas.importantes:
            nivel = "termino"
        # Una palabra repetida ("el el jardín") es un tropiezo de la voz: el reconocedor casi nunca lo inventa.
        n = j2 - j1
        if op == "insert" and gs and os[j1:j2] in (gs[max(0, i1 - n):i1], gs[i1:i1 + n]):
            nivel = "error"
        hallazgos.append(Hallazgo(
            nivel=nivel,
            tipo={"delete": "falta", "insert": "sobra", "replace": "cambia"}[op],
            guion=" ".join(v for v, _ in g[i1:i2]),
            oido=" ".join(v for v, _ in o[j1:j2]),
            contexto=" ".join(v for v, _ in g[max(0, i1 - 3):i2 + 3]),
            segundo=segundos[min(j1, len(segundos) - 1)] if segundos else None,
            pos=i1,
            largo=i2 - i1,
        ))
    total = len(ga) or 1
    return Resultado(round(iguales / total, 3) if ga else float(not oa), hallazgos)


def confirmar(primera: Resultado, segunda: Resultado) -> Resultado:
    """Baja a duda lo que solo se oyó mal en una de dos escuchas, y quita las dudas que la segunda resolvió."""
    def repetido(h: Hallazgo) -> bool:
        return any(o.pos <= h.pos + h.largo and h.pos <= o.pos + o.largo for o in segunda.hallazgos)

    quedan = []
    for h in primera.hallazgos:
        if h.nivel == "termino" or repetido(h):
            quedan.append(h)
        elif h.nivel == "error":
            quedan.append(replace(h, nivel="duda"))
    return Resultado(max(primera.coincidencia, segunda.coincidencia), quedan)
