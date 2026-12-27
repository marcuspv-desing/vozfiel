"""Revisa un audio de verdad con la orden instalada. Uso: python tests/audio_real.py jfk.flac

unittest no lo corre: necesita el reconocedor y descarga su modelo.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

GUION = "And so my fellow Americans, ask not what your country can do for you, ask what you can do for your country."


def corre(guion: str, audio: str, carpeta: Path) -> tuple[int, dict, str]:
    (carpeta / "guion.txt").write_text(guion, encoding="utf-8")
    pagina = carpeta / "revisión.html"
    p = subprocess.run(
        ["vozfiel", "audio", str(carpeta / "guion.txt"), audio, "--idioma", "en", "--json", "--reporte", str(pagina)],
        capture_output=True, encoding="utf-8",
    )
    print(p.stdout, p.stderr, sep="\n", flush=True)
    if p.returncode == 2 or not p.stdout:
        sys.exit(f"no se pudo revisar (código {p.returncode})")
    return p.returncode, json.loads(p.stdout)[audio], pagina.read_text(encoding="utf-8")


with tempfile.TemporaryDirectory() as d:
    codigo, bien, html = corre(GUION, sys.argv[1], Path(d))
    if codigo != 0 or "base64," not in html:
        sys.exit("el audio correcto no debía dar errores")
    codigo, mal, _ = corre(GUION.replace("ask not", "ask"), sys.argv[1], Path(d))
    if codigo != 1 or not any(h["oido"].lower() == "not" for h in mal["hallazgos"]):
        sys.exit("no detectó la negación de más")
print("Todo bien")
