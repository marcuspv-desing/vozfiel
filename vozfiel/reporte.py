"""Página web con el guion, las diferencias marcadas y un botón para oír cada una."""

import base64
import mimetypes
import os
import re
from difflib import SequenceMatcher
from html import escape
from pathlib import Path
from urllib.parse import quote

from .compara import Hallazgo, Resultado
from .idiomas import idioma as _idioma

TOPE = 50 * 2**20  # con más audio que esto, la página lo enlaza en vez de llevarlo dentro
NIVEL = {"error": "Error", "duda": "Duda", "termino": "Sin verificar"}
TIPO = {"falta": "No se oyó", "sobra": "Se oyó de más", "cambia": "Se oyó otra cosa"}


def _rangos(guion: str, palabras: list[str], codigo: str) -> list[tuple[int, int]]:
    """Por cada palabra comparada, de cuál a cuál palabra del guion escrito viene («3x12» se compara como tres)."""
    reglas = _idioma(codigo)
    sueltas = [(c, i) for i, p in enumerate(palabras) for _, c in reglas.palabras(p)]
    todas = [c for _, c in reglas.palabras(guion)]
    lugar: list[int | None] = [None] * len(todas)
    for a, b, n in SequenceMatcher(None, [c for c, _ in sueltas], todas, autojunk=False).get_matching_blocks():
        for k in range(n):
            lugar[b + k] = sueltas[a + k][1]
    salida, antes = [], -1
    for j, i in enumerate(lugar):
        if i is None:
            sigue = next((x for x in lugar[j:] if x is not None), len(palabras))
            salida.append((antes + 1, sigue - 1) if sigue - antes > 1 else (max(antes, 0),) * 2)
        else:
            salida.append((i, i))
            antes = i
    return salida


def _marcado(guion: str, hallazgos: list[Hallazgo], codigo: str, clave: str) -> str:
    trozos = re.split(r"(\s+)", guion.strip())
    palabras, espacios = trozos[::2], trozos[1::2] + [""]
    rangos = _rangos(guion, palabras, codigo)
    abre: dict[int, tuple[int, int]] = {}
    sobra: dict[int, list[int]] = {}
    libre = 0
    for n, h in enumerate(hallazgos):
        if not h.largo:
            sobra.setdefault(rangos[h.pos][0] if h.pos < len(rangos) else len(palabras), []).append(n)
            continue
        desde, hasta = max(rangos[h.pos][0], libre), rangos[h.pos + h.largo - 1][1]
        if desde <= hasta:
            abre[desde] = (hasta, n)
            libre = hasta + 1

    def enlace(n: int, texto: str) -> str:
        h = hallazgos[n]
        return f'<a class="marca {h.nivel} {h.tipo}" href="#{clave}-{n}" title="{NIVEL[h.nivel]}: {TIPO[h.tipo]}">{texto}</a>'

    salida, i = [], 0
    while i <= len(palabras):
        salida += [enlace(n, f"+{escape(hallazgos[n].oido)}") + " " for n in sobra.get(i, [])]
        if i == len(palabras):
            break
        hasta, n = abre.get(i, (i, -1))
        # Lo que sobra a mitad de una marca se enseña justo después de ella.
        for k in range(i + 1, hasta + 1):
            sobra.setdefault(hasta + 1, []).extend(sobra.pop(k, []))
        texto = "".join(escape(palabras[k] + (espacios[k] if k < hasta else "")) for k in range(i, hasta + 1))
        salida.append((enlace(n, texto) if n >= 0 else texto) + espacios[hasta])
        if hasta + 1 == len(palabras):
            salida.append(" ")
        i = hasta + 1
    return "".join(salida).strip()


def _reloj(s: float) -> str:
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def _hallazgo(h: Hallazgo, id_: str) -> str:
    boton = ""
    if h.segundo is not None:
        desde = max(0.0, h.segundo - 1.5)
        hasta = h.segundo + 2.5 + 0.4 * max(h.largo, len(h.oido.split()))
        boton = (f'<button type="button" data-desde="{desde:.2f}" data-hasta="{hasta:.2f}" '
                 f'aria-label="Oír en {_reloj(h.segundo)}"><span aria-hidden="true">▶</span> {_reloj(h.segundo)}</button>')
    lados = "".join(f"<div><dt>{t}</dt><dd>{escape(v) or '<i>nada</i>'}</dd></div>"
                    for t, v in (("Guion", h.guion), ("Se oyó", h.oido)))
    return (f'<li id="{id_}" class="{h.nivel}">{boton}<div><p><b>{NIVEL[h.nivel]}</b> {TIPO[h.tipo]}</p>'
            f'<dl>{lados}</dl></div></li>')


def _cuenta(n: int, uno: str, varios: str) -> str:
    return f"{n} {uno if n == 1 else varios}"


def _resumen(r: Resultado) -> str:
    n = {k: sum(h.nivel == k for h in r.hallazgos) for k in NIVEL}
    partes = [_cuenta(n["error"], "error", "errores")] if n["error"] else []
    partes += [_cuenta(n["duda"], "duda", "dudas")] if n["duda"] else []
    partes += [f"{n['termino']} sin verificar"] if n["termino"] else []
    return ", ".join(partes) or "Sin avisos"


def _fuente(audio: Path, destino: Path, dentro: bool) -> str:
    if dentro:
        tipo = mimetypes.guess_type(audio.name)[0] or "audio/mpeg"
        return f"data:{tipo};base64,{base64.b64encode(audio.read_bytes()).decode()}"
    try:
        return quote(Path(os.path.relpath(audio, destino.parent)).as_posix())
    except ValueError:  # otro disco de Windows
        return audio.resolve().as_uri()


def revisa_destino(ruta: str) -> Path:
    """Falla antes de escuchar nada, y evita escribir encima del guion o del audio."""
    destino = Path(ruta)
    if destino.suffix.lower() not in {".html", ".htm"}:
        raise ValueError(f"el reporte debe terminar en .html: {ruta}")
    if not destino.parent.is_dir():
        raise FileNotFoundError(f"no existe la carpeta del reporte: {destino.parent}")
    return destino


def escribe(destino: Path, revisados: list[tuple[str, str, Path, Resultado]], codigo: str) -> bool:
    """`revisados` es [(nombre, guion, audio, resultado)]. Devuelve si el audio va dentro de la página."""
    dentro = sum(a.stat().st_size for _, _, a, _ in revisados) <= TOPE
    con, sin = [], []
    for k, (nombre, guion, audio, r) in enumerate(revisados):
        clave = f"a{k}"
        lista = "".join(_hallazgo(h, f"{clave}-{n}") for n, h in enumerate(r.hallazgos))
        html = (f'<section aria-labelledby="{clave}"><header><h2 id="{clave}">{escape(nombre)}</h2>'
                f"<p>{_resumen(r)}</p></header>"
                f'<audio controls preload="none" src="{escape(_fuente(audio, destino, dentro))}"></audio>'
                f'<p class="fallo" hidden>Este navegador no pudo abrir el audio.</p>'
                f'<p class="guion" lang="{escape(codigo)}">{_marcado(guion, r.hallazgos, codigo, clave)}</p>'
                + (f"<ol>{lista}</ol>" if lista else "") + "</section>")
        (con if r.hallazgos else sin).append((-r.errores, -sum(h.nivel == "duda" for h in r.hallazgos), k, html))
    cuerpo = "".join(x[-1] for x in sorted(con))
    limpios = "".join(x[-1] for x in sin)
    if limpios:
        titulo = _cuenta(len(sin), "audio sin avisos", "audios sin avisos")
        cuerpo += f"<details{'' if con else ' open'}><summary>{titulo}</summary>{limpios}</details>"
    errores = sum(r.errores for *_, r in revisados)
    marcados = sum(bool(r.errores) for *_, r in revisados)
    if errores:
        titular = _cuenta(errores, "error por escuchar", "errores por escuchar")
        if len(revisados) > 1:
            titular += f" en {marcados} de {len(revisados)} audios"
    else:
        titular = "Sin errores; quedan partes por escuchar" if con else "Todas las palabras coinciden"
    destino.write_text(
        PAGINA.replace("{{titular}}", titular).replace("{{cuerpo}}", cuerpo), encoding="utf-8")
    return dentro


PAGINA = """<!doctype html>
<html lang="es">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Revisión de voz</title>
<style>
:root{color-scheme:light dark;--fondo:#fff;--texto:#1d2327;--suave:#59636b;--linea:#d9dee2;
--error:#b3261e;--error-f:#fbe6e4;--duda:#7a5200;--duda-f:#fbeecb;--termino:#2b5c8a;--termino-f:#e2edf7}
@media (prefers-color-scheme:dark){:root{--fondo:#15191c;--texto:#e6eaed;--suave:#a0abb3;--linea:#353d43;
--error:#ffb0a8;--error-f:#4c201d;--duda:#f2cb74;--duda-f:#41320f;--termino:#a5cdf1;--termino-f:#1c364d}}
*{box-sizing:border-box}
body{margin:0 auto;padding:2rem 1rem 4rem;max-width:46rem;background:var(--fondo);color:var(--texto);font:1rem/1.5 system-ui,sans-serif}
h1{font-size:1.6rem;line-height:1.25;margin:0 0 .5rem;text-wrap:balance}
h2{font-size:1.1rem;margin:0;overflow-wrap:anywhere}
p{margin:0}
.nota,section header p,dt{color:var(--suave)}
section{border-top:1px solid var(--linea);margin-top:2rem;padding-top:1.5rem}
section header{display:flex;flex-wrap:wrap;gap:.25rem 1rem;justify-content:space-between;align-items:baseline}
audio{width:100%;margin:.75rem 0}
.fallo{color:var(--error);margin-bottom:.75rem}
.guion{font-size:1.15rem;line-height:1.8;white-space:pre-line;overflow-wrap:anywhere}
.error{--c:var(--error);--f:var(--error-f)}.duda{--c:var(--duda);--f:var(--duda-f)}.termino{--c:var(--termino);--f:var(--termino-f)}
.marca{color:var(--c);background:var(--f);border-radius:3px;padding:.1em .2em;text-decoration:underline;text-underline-offset:.2em;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.marca.duda{text-decoration-style:wavy}.marca.termino{text-decoration-style:dotted}
.marca.falta{text-decoration:line-through}
.marca.sobra{font-style:italic}
ol{list-style:none;margin:1rem 0 0;padding:0}
li{display:flex;gap:1rem;align-items:flex-start;padding:.75rem;border-radius:6px;scroll-margin:1rem}
li:target{background:var(--f)}
li b{color:var(--c)}
dl{display:flex;flex-wrap:wrap;gap:.25rem 1.5rem;margin:.25rem 0 0}
dl div{display:flex;gap:.5rem}
dd{margin:0;overflow-wrap:anywhere}
button{flex:none;min-width:5.5rem;min-height:2.75rem;font:inherit;font-variant-numeric:tabular-nums;color:var(--texto);background:transparent;border:1px solid var(--suave);border-radius:6px;cursor:pointer}
button:hover,button.suena{background:var(--texto);color:var(--fondo)}
:focus-visible{outline:3px solid var(--termino);outline-offset:2px}
details{border-top:1px solid var(--linea);margin-top:2rem;padding-top:1.5rem}
summary{cursor:pointer;font-weight:600}
@media print{audio,button{display:none}}
</style>
<h1>{{titular}}</h1>
<p class="nota">Cada botón reproduce unos segundos alrededor del aviso. El reconocedor también se equivoca: escucha antes de volver a generar la voz.</p>
{{cuerpo}}
<script>
let activo = null;
function suelta() {
  if (!activo) return;
  activo.boton.classList.remove("suena");
  activo.boton.firstChild.textContent = "▶";
  activo = null;
}
for (const seccion of document.querySelectorAll("section")) {
  const audio = seccion.querySelector("audio");
  audio.addEventListener("error", () => { seccion.querySelector(".fallo").hidden = false; });
  audio.addEventListener("play", () => {
    for (const otro of document.querySelectorAll("audio")) if (otro !== audio) otro.pause();
    if (activo && activo.audio !== audio) suelta();
  });
  audio.addEventListener("timeupdate", () => {
    if (!activo || activo.audio !== audio || audio.seeking) return;
    const t = audio.currentTime;
    if (t < activo.desde - .5 || t > activo.hasta + 1) suelta();  // la persona movió el audio
    else if (t >= activo.hasta) audio.pause();
  });
  for (const fin of ["pause", "ended"]) audio.addEventListener(fin, () => {
    if (activo && activo.audio === audio) suelta();
  });
  for (const boton of seccion.querySelectorAll("button")) boton.addEventListener("click", async () => {
    if (activo && activo.boton === boton) { audio.pause(); return; }
    suelta();
    audio.currentTime = +boton.dataset.desde;
    activo = {audio, boton, desde: +boton.dataset.desde, hasta: +boton.dataset.hasta};
    boton.classList.add("suena");
    boton.firstChild.textContent = "■";
    try { await audio.play(); } catch { if (activo && activo.boton === boton) suelta(); }
  });
}
</script>
</html>
"""
