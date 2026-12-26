import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from vozfiel import cli
from vozfiel.compara import comparar
from vozfiel.normaliza import hablado
from vozfiel.numeros import a_palabras
from vozfiel.riesgos import riesgos


class Numeros(unittest.TestCase):
    def test_casos(self):
        for n, texto in {
            0: "cero", 16: "dieciséis", 21: "veintiuno", 31: "treinta y uno", 100: "cien", 101: "ciento uno",
            555: "quinientos cincuenta y cinco", 1000: "mil", 2026: "dos mil veintiséis",
            21000: "veintiún mil", 31000: "treinta y un mil", 101000: "ciento un mil",
            10**6: "un millón", 21 * 10**6 + 1: "veintiún millones uno",
        }.items():
            self.assertEqual(a_palabras(n), texto)

    def test_fuera_de_rango(self):
        with self.assertRaises(ValueError):
            a_palabras(10**9)


class Hablado(unittest.TestCase):
    def test_casos(self):
        for escrito, dicho in {
            "3x12 al 70%": "tres por doce al setenta por ciento",
            "8-12 reps": "ocho a doce reps",
            "2.5 kg": "dos punto cinco kilos",
            "1.05": "uno punto cero cinco",
            "$1,500 pesos": "mil quinientos pesos",
            "a las 7:00": "a las siete en punto",
            "90 seg": "noventa segundos",
            "3 series": "tres series",
        }.items():
            self.assertEqual(hablado(escrito), dicho)


class Comparar(unittest.TestCase):
    def limpio(self, guion, oido):
        r = comparar(guion, oido)
        self.assertEqual((r.hallazgos, r.coincidencia), ([], 1.0))

    def test_mismas_palabras_escritas_distinto(self):
        self.limpio("Descansa sesenta segundos.", "descansa 60 segundos")
        self.limpio("casi dos gramos por cada kilo", "Casi 2 gramos por cada kilo.")
        self.limpio("un hip thrust perfecto", "un hipthrust perfecto")
        self.limpio("dos punto cinco kilos", "dos coma cinco kilos")
        self.limpio("El músculo", "el musculo")

    def test_numero_distinto_es_error(self):
        r = comparar("descansa sesenta segundos", "descansa setenta segundos")
        self.assertEqual([(h.nivel, h.guion, h.oido) for h in r.hallazgos], [("error", "sesenta", "setenta")])

    def test_negacion_perdida_es_error(self):
        self.assertEqual(comparar("la barra no baja", "la barra baja").errores, 1)

    def test_enie_importa(self):
        self.assertEqual(len(comparar("diez años", "diez anos").hallazgos), 1)

    def test_palabra_parecida_es_duda(self):
        r = comparar("junta las escápulas", "junta las escápula")
        self.assertEqual((r.errores, len(r.hallazgos)), (0, 1))

    def test_audio_cortado_y_mudo(self):
        self.assertEqual(comparar("Guárdalo y compártelo con tu equipo", "Guárdalo y").errores, 1)
        r = comparar("hola a todos", "")
        self.assertEqual((r.errores, r.coincidencia), (1, 0.0))

    def test_mismo_sonido(self):
        self.limpio("Descansa y empuja", "descanza y enpuja")
        self.limpio("pies a la barra", "pieza la barra")
        self.assertEqual(len(comparar("la caza", "la cacha").hallazgos), 1)

    def test_palabra_perdida(self):
        self.assertEqual(comparar("aprieta el abdomen fuerte", "aprieta el fuerte").errores, 1)
        self.assertEqual(comparar("sube y baja", "sube baja").errores, 0)

    def test_terminos(self):
        def niveles(guion, oido):
            return [h.nivel for h in comparar(guion, oido, terminos=["coach", " Vallarta Strength"]).hallazgos]
        self.assertEqual(niveles("tu coach te ayuda", "tu coche te ayuda"), ["termino"])
        self.assertEqual(niveles("app de Vallarta Strength", "app te da ahora"), ["termino"])
        self.assertEqual(niveles("tu coach no viene", "tu coche viene"), ["error"])
        self.assertEqual(niveles("tu coach viene", "tu viene"), ["error"])

    def test_decimal_partido(self):
        r = comparar("uno punto seis gramos hoy", "", [("1", 0.0), (".6", 0.2), ("gramos", 0.5), ("ayer", 0.9)])
        self.assertEqual([(h.guion, h.segundo) for h in r.hallazgos], [("hoy", 0.9)])

    def test_segundo(self):
        r = comparar("sube diez kilos", "", [("Sube", 0.1), ("seis", 0.5), ("kilos", 0.9)])
        self.assertEqual(r.hallazgos[0].segundo, 0.5)

    def test_porcentaje_partido(self):
        self.assertEqual(comparar("al setenta por ciento", "", [("al", 0), ("70", 1), ("%", 2)]).hallazgos, [])


class Riesgos(unittest.TestCase):
    def test_tipos(self):
        r = riesgos("Haz 3x12 con 20 kg al 70% de tu 1RM, RIR 1-2, a las 7:30 en @gym")
        self.assertEqual([x["tipo"] for x in r],
                         ["series", "unidad", "porcentaje", "sigla", "sigla", "rango", "hora", "enlace"])
        self.assertEqual(r[0]["sugerencia"], "tres por doce")

    def test_guion_limpio_y_mayusculas(self):
        self.assertEqual(riesgos("Nivel uno. Baja controlado, en T."), [])
        self.assertEqual(riesgos("BAJA MUY DESPACIO"), [])


class Cli(unittest.TestCase):
    def corre(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as o, contextlib.redirect_stderr(io.StringIO()) as e:
            return cli.main(list(args)), o.getvalue(), e.getvalue()

    def test_codigos_de_salida(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "g.txt").write_text("sube diez kilos", encoding="utf-8")
            (d / "bien.txt").write_text("Sube 10 kilos", encoding="utf-8")
            (d / "mal.txt").write_text("Sube 6 kilos", encoding="utf-8")
            self.assertEqual(self.corre("comparar", str(d / "g.txt"), str(d / "bien.txt"))[0], 0)
            self.assertEqual(self.corre("comparar", str(d / "g.txt"), str(d / "mal.txt"))[0], 1)
            self.assertEqual(self.corre("comparar", str(d / "g.txt"), str(d / "nada.txt"))[0], 2)

    def test_lote(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "v.json").write_text(json.dumps({"a": {"texto": "nivel uno"}, "b": "nivel dos"}), encoding="utf-8")
            (d / "a.mp3").touch()
            codigo, _, err = self.corre("lote", str(d / "v.json"), str(d))
            self.assertEqual(codigo, 2)
            self.assertIn("b.mp3", err)
            (d / "b.mp3").touch()
            def falso(ruta, _):
                return [("nivel", 0.0), ("1", 0.4)]

            with mock.patch.object(cli, "transcribir", falso):
                codigo, salida, _ = self.corre("lote", str(d / "v.json"), str(d), "--json")
            datos = json.loads(salida)
            self.assertEqual((codigo, datos["a"]["errores"], datos["b"]["errores"]), (1, 0, 1))


if __name__ == "__main__":
    unittest.main()
