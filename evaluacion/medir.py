"""Mide un idioma con voces generadas: python evaluacion/medir.py en

Cada renglón de en.txt es "guion | lo que la voz dice mal". Las primeras 20 frases sirven para
ajustar las reglas; las demás son la medida que cuenta. Necesita `pip install edge-tts`, que
manda las frases al servicio de voz de Microsoft. Los audios quedan en evaluacion/audios.
"""

import asyncio
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).parent
sys.path.insert(0, str(AQUI.parent))
from vozfiel.compara import comparar  # noqa: E402
from vozfiel.reconoce import transcribir  # noqa: E402

VOCES = {
    "en": ("en-US-GuyNeural", "en-US-JennyNeural"),
    "pt": ("pt-BR-AntonioNeural", "pt-BR-FranciscaNeural"),
}
AJUSTE = 20


async def _generar(pendientes: list[tuple[Path, str, str]]) -> None:
    import edge_tts

    turno = asyncio.Semaphore(4)

    async def uno(ruta: Path, texto: str, voz: str) -> None:
        async with turno:
            temporal = ruta.with_suffix(".tmp")
            await edge_tts.Communicate(texto, voz).save(str(temporal))
            temporal.replace(ruta)

    await asyncio.gather(*(uno(*p) for p in pendientes))


def main(codigo: str) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    renglones = (AQUI / f"{codigo}.txt").read_text(encoding="utf-8").splitlines()
    frases = [tuple(p.strip() for p in r.split("|")) for r in renglones if r.strip()]
    carpeta = AQUI / "audios" / codigo
    carpeta.mkdir(parents=True, exist_ok=True)
    clips = []  # (nombre, guion, texto que se dice, voz, ajuste, alterado)
    for i, (guion, mal) in enumerate(frases):
        for v, voz in enumerate(VOCES[codigo]):
            clips.append((f"{i:02}-{v}-bien", guion, guion, voz, i < AJUSTE, False))
        clips.append((f"{i:02}-mal", guion, mal, VOCES[codigo][i % 2], i < AJUSTE, True))

    pendientes = [(carpeta / f"{n}.mp3", texto, voz) for n, _, texto, voz, *_ in clips]
    asyncio.run(_generar([p for p in pendientes if not p[0].exists()]))

    guardado = carpeta / "transcripciones.json"
    oido = json.loads(guardado.read_text(encoding="utf-8")) if guardado.exists() else {}
    faltan = [c[0] for c in clips if c[0] not in oido]
    if faltan:
        transcribir(str(carpeta / f"{faltan[0]}.mp3"), idioma=codigo)  # carga el modelo una sola vez
        with ThreadPoolExecutor(2) as hilos:
            hechas = hilos.map(lambda n: transcribir(str(carpeta / f"{n}.mp3"), idioma=codigo), faltan)
            oido |= dict(zip(faltan, hechas))
        guardado.write_text(json.dumps(oido, ensure_ascii=False), encoding="utf-8")

    for ajuste in (True, False):
        print(f"\n== {'frases de ajuste' if ajuste else 'frases reservadas'}")
        limpias = dudas = errores = buenas = vistas = como_error = malas = 0
        for nombre, guion, dicho, _, es_ajuste, alterado in clips:
            if es_ajuste != ajuste:
                continue
            r = comparar(guion, "", oido[nombre], idioma=codigo)
            if alterado:
                malas += 1
                vistas += bool(r.hallazgos)
                como_error += r.errores > 0
                if not r.errores:
                    print(f"  sin error {nombre}: se dijo «{dicho}», se oyó «{' '.join(p for p, _ in oido[nombre])}»")
                continue
            buenas += 1
            limpias += not r.hallazgos
            errores += r.errores > 0
            dudas += bool(r.hallazgos) and not r.errores
            for h in r.hallazgos:
                print(f"  {h.nivel} {nombre} {h.tipo}: «{h.guion}» -> «{h.oido}»")
        print(f"audios correctos: {limpias} limpios, {dudas} solo con dudas, {errores} con error, de {buenas}")
        print(f"audios alterados: {vistas} señalados, {como_error} como error, de {malas}")


if __name__ == "__main__":
    main(sys.argv[1])
