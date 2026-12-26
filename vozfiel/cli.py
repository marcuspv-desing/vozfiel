"""Uso: vozfiel guion | comparar | audio | lote. Sale con 0 (bien), 1 (hay errores) o 2 (no se pudo revisar)."""

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .compara import Resultado, comparar, confirmar
from .idiomas import CON_REGLAS, idioma
from .reconoce import SinReconocedor, transcribir
from .reporte import escribe, revisa_destino
from .riesgos import riesgos
from .riesgos import terminos as sugiere


def _leer(ruta: str) -> str:
    return sys.stdin.read() if ruta == "-" else Path(ruta).read_text(encoding="utf-8-sig")


def _pinta(nombre: str, r: Resultado) -> None:
    print(f"{nombre}: {r.coincidencia:.0%} del guion, {r.errores} errores, "
          f"{sum(h.nivel == 'duda' for h in r.hallazgos)} dudas")
    sueltos = [h for h in r.hallazgos if h.nivel == "termino"]
    if sueltos:
        print("  sin verificar: " + ", ".join(
            f"«{h.guion}»" + (f" {h.segundo:.1f}s" if h.segundo is not None else "") for h in sueltos))
    for h in r.hallazgos:
        if h.nivel == "termino":
            continue
        cuando = f"{h.segundo:.1f}s " if h.segundo is not None else ""
        print(f"  {h.nivel.upper():5} {cuando}{h.tipo}: «{h.guion}» -> «{h.oido}»   (…{h.contexto}…)")


def _lineas(datos: dict) -> dict[str, str]:
    """Acepta {clave: texto} o {clave: {"texto": ...}}."""
    lineas = {k: v if isinstance(v, str) else v.get("texto") for k, v in datos.items()}
    malas = [k for k, v in lineas.items() if not isinstance(v, str)]
    if malas or not lineas:
        raise ValueError(f"el JSON no tiene texto en: {', '.join(malas) or 'ninguna clave'}")
    return lineas


def _ejecuta(a: argparse.Namespace) -> int:
    codigo = idioma(a.idioma).codigo
    if codigo not in CON_REGLAS:
        print(f"vozfiel: «{codigo}» no tiene reglas propias; las cifras quedan sin verificar", file=sys.stderr)
    if a.orden == "guion":
        guion = _leer(a.guion)
        avisos = riesgos(guion, codigo)
        if a.json:
            print(json.dumps(avisos, ensure_ascii=False, indent=2))
        else:
            for r in avisos:
                sug = f" -> «{r['sugerencia']}»" if r["sugerencia"] else ""
                print(f"{r['tipo']}: «{r['texto']}»{sug}   {r['motivo']}")
            print(f"{len(avisos)} partes por revisar")
            if dificiles := sugiere(guion, codigo):
                print(f'Al revisar el audio, usa: --terminos "{",".join(dificiles)}"')
        return 0  # son avisos, no errores

    def terminos(guion: str) -> list[str]:
        return sugiere(guion, codigo) if a.terminos == "auto" else a.terminos.split(",")

    def revisa(guion: str, audio: str) -> Resultado:
        dificiles = terminos(guion)
        r = comparar(guion, "", transcribir(audio, a.modelo, codigo), dificiles, codigo)
        if any(h.nivel != "termino" for h in r.hallazgos):
            oido = transcribir(audio, a.modelo, codigo, lento=True)
            r = confirmar(r, comparar(guion, "", oido, dificiles, codigo))
        return r

    destino = revisa_destino(a.reporte) if getattr(a, "reporte", None) else None
    revisados: list[tuple[str, str, Path, Resultado]] = []
    if a.orden == "comparar":
        guion = _leer(a.guion)
        oido = _leer(a.transcripcion)
        resultados = {a.transcripcion: comparar(guion, oido, terminos=terminos(guion), idioma=codigo)}
    elif a.orden == "audio":
        guion = _leer(a.guion)
        resultados = {a.audio: revisa(guion, a.audio)}
        revisados = [(Path(a.audio).name, guion, Path(a.audio), resultados[a.audio])]
    else:
        lineas = _lineas(json.loads(_leer(a.json_guion)))
        audios = {k: Path(a.carpeta) / f"{k}.{a.ext}" for k in lineas}
        faltan = [str(p) for p in audios.values() if not p.is_file()]
        if faltan:
            raise FileNotFoundError("no existen estos audios: " + ", ".join(faltan))
        resultados = {k: revisa(lineas[k], str(p)) for k, p in audios.items()}
        revisados = [(k, lineas[k], audios[k], r) for k, r in resultados.items()]

    if a.json:
        print(json.dumps({k: r.como_dict() for k, r in resultados.items()}, ensure_ascii=False, indent=2))
    else:
        for k, r in resultados.items():
            _pinta(k, r)
    if destino:
        dentro = escribe(destino, revisados, codigo)
        nota = "" if dentro else " (los audios pesan mucho: no los muevas de lugar)"
        print(f"reporte: {destino}{nota}", file=sys.stderr)
    return int(any(r.errores for r in resultados.values()))


def main(argv: list[str] | None = None) -> int:
    for flujo in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")  # Windows usa otra codificación por omisión
    p = argparse.ArgumentParser(prog="vozfiel", description="Comprueba que una voz generada dijo lo que decía el guion.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="orden", required=True)
    s = sub.add_parser("guion", help="avisa qué partes del guion suelen leerse mal")
    s.add_argument("guion", help="archivo de texto, o - para leer de la entrada")
    s = sub.add_parser("comparar", help="compara un guion con una transcripción que ya tienes")
    s.add_argument("guion")
    s.add_argument("transcripcion")
    s = sub.add_parser("audio", help="escucha un audio y lo compara con su guion")
    s.add_argument("guion")
    s.add_argument("audio")
    s = sub.add_parser("lote", help="revisa varios audios: {clave: texto} contra carpeta/clave.mp3")
    s.add_argument("json_guion")
    s.add_argument("carpeta")
    s.add_argument("--ext", default="mp3")
    for nombre, s in sub.choices.items():
        s.add_argument("--idioma", default="es", help="es, en, pt u otro código que Whisper reconozca (es por omisión)")
        s.add_argument("--json", action="store_true", help="salida para programas")
        if nombre != "guion":
            s.add_argument("--terminos", default="", help="marcas, siglas y palabras de otro idioma, separadas por comas; auto las busca en el guion")
        if nombre in {"audio", "lote"}:
            s.add_argument("--modelo", default="small", help="modelo de Whisper (small por omisión)")
            s.add_argument("--reporte", metavar="PAGINA.html", help="crea una página para ver y oír cada diferencia")
    a = p.parse_args(argv)
    try:
        return _ejecuta(a)
    except (OSError, ValueError, SinReconocedor) as e:
        print(f"vozfiel: {e}", file=sys.stderr)
        return 2
