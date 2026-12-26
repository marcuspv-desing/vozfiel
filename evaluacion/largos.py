"""Mide audios de más de un minuto, uno correcto y uno con cinco cambios por idioma.

Uso: python evaluacion/largos.py. Necesita `pip install edge-tts` (manda los textos a Microsoft).
"""

import asyncio
import json
import sys

from medir import AQUI, _generar

from vozfiel.compara import comparar, confirmar
from vozfiel.reconoce import transcribir

sys.stdout.reconfigure(encoding="utf-8")
carpeta = AQUI / "audios" / "largos"
carpeta.mkdir(parents=True, exist_ok=True)
for codigo, d in json.loads((AQUI / "largos.json").read_text(encoding="utf-8")).items():
    mal = d["texto"]
    for antes, despues in d["cambios"]:
        mal = mal.replace(antes, despues)
    rutas = {"bien": (carpeta / f"{codigo}-bien.mp3", d["texto"]), "mal": (carpeta / f"{codigo}-mal.mp3", mal)}
    asyncio.run(_generar([(r, t, d["voz"]) for r, t in rutas.values() if not r.exists()]))
    for nombre, (ruta, _) in rutas.items():
        oido = transcribir(str(ruta), idioma=codigo)
        r = comparar(d["texto"], "", oido, idioma=codigo)
        if r.hallazgos:
            r = confirmar(r, comparar(d["texto"], "", transcribir(str(ruta), idioma=codigo, lento=True), idioma=codigo))
        print(f"\n== {codigo} {nombre}: {oido[-1][1]:.0f}s, {r.coincidencia:.1%}, {r.errores} errores, {len(r.hallazgos)} avisos")
        for h in r.hallazgos:
            print(f"  {h.nivel} {h.segundo}s {h.tipo}: «{h.guion}» -> «{h.oido}»")
