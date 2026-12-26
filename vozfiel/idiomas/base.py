"""Lo que hay que saber de un idioma para comparar un guion con una voz."""

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property

LIMITE = 10**9
Reglas = list[tuple[str, str | Callable[[re.Match], str]]]


def _aplica(reglas: Reglas, texto: str) -> str:
    for patron, cambio in reglas:
        texto = re.sub(patron, cambio, texto, flags=re.I)
    return texto


@dataclass(frozen=True)
class Idioma:
    codigo: str
    a_palabras: Callable[[int], str] | None = None  # None: modo básico, no interpreta cifras
    decimal: str = "."  # el otro signo separa miles
    signos_mixtos: bool = False  # se escribe 1,500 o 1.500 según el país: decide la cantidad de cifras
    ambiguos: str = ""  # signos que otra región lee distinto delante de tres cifras; vacío: el decimal
    decimal_dicho: tuple[str, ...] = ()  # la primera forma es la que se muestra
    por: str = ""  # 3x12
    a: str = ""  # 8-12
    por_ciento: str = ""
    grados: str = ""
    y: str = "&"
    mas: str = "+"
    monedas: dict[str, str] = field(default_factory=dict)
    centavos: str = ""  # vacío: los decimales del dinero se leen como cualquier decimal
    con: str = ""  # "doce pesos CON cincuenta centavos"; vacío: la misma palabra que `y`
    singular: dict[str, str] = field(default_factory=dict)
    hora: Callable[[int, int], str] | None = None
    unidades: dict[str, str] = field(default_factory=dict)
    antes: Reglas = field(default_factory=list)  # sobre el texto escrito
    despues: Reglas = field(default_factory=list)  # cuando ya no hay cifras
    equivalentes: dict[str, str] = field(default_factory=dict)  # formas que se escriben indistintamente
    criticas: frozenset[str] = frozenset()  # negaciones: perder una cambia el mensaje
    no_numericas: frozenset[str] = frozenset()  # la "y" de "treinta y uno"
    conserva: str = ""  # letras que no son una vocal con tilde
    sonidos: Reglas = field(default_factory=list)
    ajena: str = r"(?!)"  # cómo se ve una palabra que no parece del idioma

    @cached_property
    def patron_numero(self) -> str:
        if self.signos_mixtos:
            return r"(?:\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?(?!\d)|\d+(?:[.,]\d+)?)"
        miles = "," if self.decimal == "." else "."
        return rf"\d+(?:\{miles}\d{{3}})*(?:\{self.decimal}\d+)?"

    @cached_property
    def patron_unidad(self) -> str:
        # Una letra sola solo es unidad en minúscula: "5 g" son gramos, "5G" no.
        largas = sorted((u for u in self.unidades if len(u) > 1), key=len, reverse=True)
        letras = "".join(u for u in self.unidades if len(u) == 1)
        partes = [f"(?i:{'|'.join(largas)})"] if largas else []
        return "|".join(partes + ([f"[{letras}]"] if letras else [])) or r"(?!)"

    @cached_property
    def palabras_numero(self) -> frozenset[str]:
        if not self.a_palabras:
            return frozenset()
        dichas = " ".join(self.a_palabras(n) for n in [*range(101), *range(200, 1000, 100), 1000])
        return frozenset(self.clave(p) for p in re.findall(r"\w+", dichas)) - self.no_numericas

    @cached_property
    def importantes(self) -> frozenset[str]:
        return self.palabras_numero | self.criticas

    def _uno(self, plural: str) -> str:
        return self.singular.get(plural) or re.sub(r"s$", "", plural)

    def _con_nombre(self, numero: str, nombre: str) -> str:
        return f"{numero} {self._uno(nombre) if numero == '1' else nombre}"

    def _partes(self, numero: str) -> tuple[str, str]:
        """'1,500.25' -> ('1500', '25')"""
        if self.signos_mixtos:
            *miles, final = re.split(r"[.,]", numero)
            if not miles:
                return final, ""
            return ("".join([*miles, final]), "") if len(final) == 3 else ("".join(miles), final)
        entero, _, decimal = numero.replace("," if self.decimal == "." else ".", "").partition(self.decimal)
        return entero, decimal

    def _dinero(self, numero: str, moneda: str) -> str:
        entero, centavos = self._partes(numero)
        if not self.centavos or len(centavos) != 2:
            return self._con_nombre(numero, moneda)
        salida = self._con_nombre(entero, moneda)
        if int(centavos):
            salida += f" {self.con or self.y} " + self._con_nombre(str(int(centavos)), self.centavos)
        return salida

    def _numero(self, texto: str) -> str:
        entero, decimal = self._partes(texto)
        if int(entero) >= LIMITE:
            return " ".join(self.a_palabras(int(d)) for d in entero)
        salida = self.a_palabras(int(entero))
        if decimal:
            ceros = len(decimal) - len(decimal.lstrip("0"))
            resto = decimal[ceros:]
            partes = [self.a_palabras(0)] * ceros
            if resto:
                juntas = self.codigo != "en" and len(resto) < 3  # en inglés, 2.25 es "two point two five"
                partes += [self.a_palabras(int(resto))] if juntas else [self.a_palabras(int(d)) for d in resto]
            salida += f" {self.decimal_dicho[0]} " + " ".join(partes)
        return salida

    def hablado(self, texto: str) -> str:
        """'3x12 al 70%' -> 'tres por doce al setenta por ciento'."""
        t = unicodedata.normalize("NFC", texto).replace("’", "'")
        if not self.a_palabras:
            return re.sub(r"\s+", " ", t).strip()
        num = self.patron_numero
        t = _aplica(self.antes, t)
        for simbolo, moneda in self.monedas.items():
            signo = re.escape(simbolo).replace(r"\$", r"\s?\$")  # el reconocedor escribe "R $5"
            t = re.sub(rf"{signo}\s*({num})(?:\s*{moneda}\b)?", lambda m: self._dinero(m[1], moneda), t)
        t = re.sub(r"(?<=\d)\s*[x×]\s*(?=\d)", f" {self.por} ", t, flags=re.I)
        t = re.sub(r"(?<=\d)\s*[-–]\s*(?=\d)", f" {self.a} ", t)
        t = re.sub(r"\b(\d{1,2}):(\d{2})\b", lambda m: self.hora(int(m[1]), int(m[2])), t)
        t = re.sub(r"(?<=\d)\s*[°º](?:\s*[CF]\b)?", f" {self.grados}", t)
        t = re.sub(r"(?<=\d)\s*%", f" {self.por_ciento}", t)
        t = re.sub(
            rf"({num})\s*({self.patron_unidad})\b(?!/)",
            lambda m: self._con_nombre(m[1], self.unidades.get(m[2]) or self.unidades[m[2].lower()]), t,
        )
        t = re.sub(num, lambda m: f" {self._numero(m[0])} ", t)
        t = t.replace("&", f" {self.y} ").replace("+", f" {self.mas} ")
        return re.sub(r"\s+", " ", _aplica(self.despues, t)).strip()

    def clave(self, palabra: str) -> str:
        """Cómo se compara: sin mayúsculas ni tildes, y con una sola forma para las equivalentes."""
        palabra = palabra.lower()
        if not self.a_palabras:
            return palabra
        if palabra in self.equivalentes:
            return self.equivalentes[palabra]
        plana = "".join(
            c if c in self.conserva else unicodedata.normalize("NFD", c)[0] for c in unicodedata.normalize("NFC", palabra)
        )
        return self.equivalentes.get(plana, plana)

    def sonido(self, clave: str) -> str:
        return _aplica(self.sonidos, clave)

    def palabras(self, texto: str) -> list[tuple[str, str]]:
        """Pares (como se muestra, como se compara)."""
        # \w no incluye las vocales combinadas del hindi o el tamil: ahí se separa por espacios.
        vistas = re.findall(r"[^\W_]+", self.hablado(texto)) if self.a_palabras else [
            p for p in (re.sub(r"^[^\w]+|[^\w\u0300-\u036f\u0900-\u0dff]+$", "", x) for x in self.hablado(texto).split()) if p
        ]
        pares = [(v, self.clave(v)) for v in vistas]
        formas = {self.clave(p) for p in self.decimal_dicho}
        for i in range(1, len(pares) - 1):
            if pares[i][1] in formas and {pares[i - 1][1], pares[i + 1][1]} <= self.palabras_numero:
                pares[i] = (pares[i][0], self.clave(self.decimal_dicho[0]))
        return pares
