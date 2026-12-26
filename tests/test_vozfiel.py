import contextlib
import io
import json
import re
import tempfile
import unittest
from html import unescape as html_a_texto
from pathlib import Path
from unittest import mock

from vozfiel import cli
from vozfiel.compara import comparar, confirmar
from vozfiel.idiomas import en, es, idioma, pt
from vozfiel.reporte import _marcado
from vozfiel.riesgos import riesgos, terminos


class Numeros(unittest.TestCase):
    def test_casos(self):
        for n, texto in {
            0: "cero", 16: "dieciséis", 21: "veintiuno", 31: "treinta y uno", 100: "cien", 101: "ciento uno",
            555: "quinientos cincuenta y cinco", 1000: "mil", 2026: "dos mil veintiséis",
            21000: "veintiún mil", 31000: "treinta y un mil", 101000: "ciento un mil",
            10**6: "un millón", 21 * 10**6 + 1: "veintiún millones uno",
        }.items():
            self.assertEqual(es.a_palabras(n), texto)

    def test_fuera_de_rango(self):
        with self.assertRaises(ValueError):
            es.a_palabras(10**9)


    def test_otros_idiomas(self):
        for n, ingles, portugues in [
            (15, "fifteen", "quinze"), (42, "forty two", "quarenta e dois"), (100, "one hundred", "cem"),
            (123, "one hundred twenty three", "cento e vinte e três"), (1100, "one thousand one hundred", "mil e cem"),
            (1234, "one thousand two hundred thirty four", "mil duzentos e trinta e quatro"),
            (2026, "two thousand twenty six", "dois mil e vinte e seis"),
            (10**6, "one million", "um milhão"),
        ]:
            self.assertEqual((en.a_palabras(n), pt.a_palabras(n)), (ingles, portugues))
        self.assertEqual([en.ordinal(n) for n in (1, 3, 12, 20, 21)],
                         ["first", "third", "twelfth", "twentieth", "twenty first"])


class Hablado(unittest.TestCase):
    def test_casos(self):
        for escrito, dicho in {
            "3x12 al 70%": "tres por doce al setenta por ciento",
            "8-12 reps": "ocho a doce reps",
            "2.5 kg": "dos punto cinco kilos",
            "2,5 kg": "dos punto cinco kilos",
            "1.200 o 1,200": "mil doscientos o mil doscientos",
            "$1,500.50": "mil quinientos pesos con cincuenta centavos",
            "a las 8.30": "a las ocho treinta",
            "7.45 de la mañana": "siete cuarenta y cinco de la mañana",
            "1.05": "uno punto cero cinco",
            "$1,500 pesos": "mil quinientos pesos",
            "a las 7:00": "a las siete en punto",
            "90 seg": "noventa segundos",
            "3 series": "tres series",
        }.items():
            self.assertEqual(idioma("es").hablado(escrito), dicho)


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

    def test_palabra_repetida(self):
        self.assertEqual(comparar("pero el jardín", "pero el el jardín").errores, 1)

    def test_segunda_escucha(self):
        guion = "copia la rutina de hoy y descansa sesenta segundos"
        primera = comparar(guion, "cotear la rutina de hoy y descansa setenta segundos")
        r = confirmar(primera, comparar(guion, "copia la rutina de hoy y descansa setenta segundos"))
        self.assertEqual([(h.nivel, h.oido) for h in r.hallazgos], [("duda", "cotear"), ("error", "setenta")])
        r = confirmar(comparar("junta las escápulas", "junta las escápula"), comparar("junta las escápulas", "junta las escápulas"))
        self.assertEqual(r.hallazgos, [])

    def test_segundo(self):
        r = comparar("sube diez kilos", "", [("Sube", 0.1), ("seis", 0.5), ("kilos", 0.9)])
        self.assertEqual(r.hallazgos[0].segundo, 0.5)

    def test_porcentaje_partido(self):
        self.assertEqual(comparar("al setenta por ciento", "", [("al", 0), ("70", 1), ("%", 2)]).hallazgos, [])


class OtrosIdiomas(unittest.TestCase):
    def test_hablado(self):
        for codigo, casos in {
            "en": {
                "3x12 at 70%": "three by twelve at seventy percent",
                "It’s $2.50, don't wait": "It is two dollars and fifty cents, do not wait",
                "$1 and 1 lb": "one dollar and one pound",
                "at 7:00 a.m. or 7:05pm": "at seven am or seven oh five pm",
                "the 21st, 5G, 5 g": "the twenty first, five G, five grams",
                "7.45 in the morning": "seven forty five in the morning",
                "350°F": "three hundred fifty degrees",
                "2.25 miles": "two point two five miles",
                "a hundred and twenty": "one hundred twenty",
            },
            "pt": {
                "1.500 pessoas": "mil e quinhentos pessoas",
                "2,5 kg": "dois vírgula cinco quilos",
                "R$ 2,50 às 7h30": "dois reais e cinquenta centavos às sete e trinta",
                "R$ 1": "um real",
                "R $1.500 a 180ºC": "mil e quinhentos reais a cento e oitenta graus",
                "sete horas e trinta": "sete e trinta",
                "8-12 a 70%": "oito a doze a setenta por cento",
            },
        }.items():
            for escrito, dicho in casos.items():
                self.assertEqual(idioma(codigo).hablado(escrito), dicho)

    def test_comparar(self):
        for codigo, guion, oido, errores, hallazgos in [
            ("en", "You're going to lift sixty pounds", "You are going to lift 60 lbs.", 0, 0),
            ("en", "Don't rest for sixty seconds", "Do rest for 60 seconds", 1, 1),
            ("en", "Rest for fifteen minutes", "Rest for 50 minutes", 1, 1),
            ("en-US", "one hundred and five people", "105 people", 0, 0),
            ("pt", "Duas vezes, não três", "2 vezes, não 3", 0, 0),
            ("pt", "Não descanse sessenta segundos", "Descanse 70 segundos", 2, 2),
            ("pt", "um vírgula cinco litros", "1,5 litros", 0, 0),
            ("pt", "o suco é de laranja", "o suco e de laranja", 1, 1),
            ("fr", "La cuisine est prête", "la cuisine est prête.", 0, 0),
            ("fr", "La cuisine est prête", "La maison est prête", 1, 1),
            ("fr", "soixante minutes", "60 minutes", 0, 1),
        ]:
            with self.subTest(guion=guion):
                r = comparar(guion, oido, idioma=codigo)
                self.assertEqual((r.errores, len(r.hallazgos)), (errores, hallazgos))

    def test_segundos_aunque_cambie_el_numero_de_palabras(self):
        r = comparar("one hundred and five cats", "", [("one", 0), ("hundred", 1), ("and", 2), ("five", 3), ("dogs", 4)], idioma="en")
        self.assertEqual([h.segundo for h in r.hallazgos], [4])

    def test_no_admitidos(self):
        for codigo in ("ja", "zh-CN", "español"):
            with self.assertRaises(ValueError):
                idioma(codigo)

    def test_riesgos(self):
        self.assertEqual([(x["tipo"], x["sugerencia"]) for x in riesgos("Paga R$ 5 por 1.500 g", "pt")],
                         [("dinero", "cinco reais"), ("unidad", "mil e quinhentos gramas")])
        self.assertEqual([x["sugerencia"] for x in riesgos("à 70%", "fr")], [None])


class Riesgos(unittest.TestCase):
    def test_tipos(self):
        r = riesgos("Haz 3x12 con 20 kg al 70% de tu 1RM, RIR 1-2, a las 7:30 en @gym")
        self.assertEqual([x["tipo"] for x in r],
                         ["series", "unidad", "porcentaje", "sigla", "sigla", "rango", "hora", "enlace"])
        self.assertEqual(r[0]["sugerencia"], "tres por doce")

    def test_terminos_sugeridos(self):
        self.assertEqual(
            terminos("Tu coach te programa el RIR en la app de Vallarta Strength, y el coach te cuida."),
            ["coach", "RIR", "app", "Vallarta Strength"])
        self.assertEqual(terminos("Baja un kilo. Nada de club: reloj, actividad y pared."), ["club"])
        self.assertEqual(terminos("ESTO ES UN TÍTULO"), [])

    def test_cifras_que_cambian_con_el_pais(self):
        self.assertEqual([(x["tipo"], x["sugerencia"]) for x in riesgos("Cuesta $7,999 y fueron 1,200")],
                         [("dinero", "siete mil novecientos noventa y nueve pesos"), ("ambiguo", None)])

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

    def test_terminos_auto(self):
        with tempfile.TemporaryDirectory() as d:
            g, t = Path(d, "g.txt"), Path(d, "t.txt")
            g.write_text("tu coach no descansa", encoding="utf-8")
            t.write_text("tu coche no descansa", encoding="utf-8")
            codigo, salida, _ = self.corre("comparar", str(g), str(t), "--terminos", "auto")
            self.assertEqual(codigo, 0)
            self.assertIn("sin verificar: «coach»", salida)

    def test_lote(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "v.json").write_text(json.dumps({"a": {"texto": "nivel uno"}, "b": "nivel dos"}), encoding="utf-8")
            (d / "a.mp3").touch()
            codigo, _, err = self.corre("lote", str(d / "v.json"), str(d))
            self.assertEqual(codigo, 2)
            self.assertIn("b.mp3", err)
            (d / "b.mp3").touch()
            def falso(ruta, *_, **__):
                return [("nivel", 0.0), ("1", 0.4)]

            with mock.patch.object(cli, "transcribir", falso):
                codigo, salida, _ = self.corre("lote", str(d / "v.json"), str(d), "--json")
            datos = json.loads(salida)
            self.assertEqual((codigo, datos["a"]["errores"], datos["b"]["errores"]), (1, 0, 1))


class Reporte(unittest.TestCase):
    def marcas(self, guion, oido, codigo="es"):
        html = _marcado(guion, comparar(guion, oido, idioma=codigo).hallazgos, codigo, "a0")
        marcas = [re.sub("<.*?>", "", m) for m in re.findall(r"<a .*?</a>", html)]
        return marcas, re.sub("<.*?>", "", html)

    def test_marca_el_guion_escrito(self):
        for guion, oido, espera in [
            ("Descansa 60 segundos, sin prisa.", "descansa setenta segundos sin prisa", ["60"]),
            ("Haz 3x12 con calma.", "haz cuatro por doce con calma", ["3x12"]),
            ("Cuesta $7,999 al mes.", "cuesta seis mil novecientos noventa y nueve pesos al mes", ["$7,999"]),
            ("Duerme de siete a nueve horas.", "duerme de siete", ["a nueve horas."]),
            ("Sube el banco.", "sube el banco otra vez", ["+otra vez"]),
            ("Sube el banco.", "ahora mismo sube el banco", ["+ahora mismo"]),
            ("", "hola a todos", ["+hola a todos"]),
        ]:
            with self.subTest(guion=guion, oido=oido):
                self.assertEqual(self.marcas(guion, oido)[0], espera)

    def test_no_pierde_texto(self):
        for codigo, ruta in (("es", "es"), ("en", "en"), ("pt", "pt")):
            lineas = (Path(__file__).parent.parent / "evaluacion" / f"{ruta}.txt").read_text(encoding="utf-8").splitlines()
            for linea in lineas:
                bien, mal = (x.strip() for x in linea.split("|"))
                marcas, texto = self.marcas(bien, mal, codigo)
                with self.subTest(linea=linea):
                    self.assertTrue(marcas or not comparar(bien, mal, idioma=codigo).hallazgos)
                    for m in marcas:
                        if m.startswith("+"):
                            texto = texto.replace(m, "", 1)
                    self.assertEqual(" ".join(html_a_texto(texto).split()), " ".join(bien.split()))

    def test_orden_audio(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "g.txt").write_text("no subas <b>diez</b> kilos", encoding="utf-8")
            (d / "voz 1.mp3").write_bytes(b"abc")
            args = ["audio", str(d / "g.txt"), str(d / "voz 1.mp3"), "--json", "--reporte"]

            def falso(*_, **__):
                return [("no", 0.0), ("subas", 0.4), ("seis", 0.9), ("kilos", 1.2)]

            corre = Cli().corre
            with mock.patch.object(cli, "transcribir", falso):
                codigo, salida, _ = corre(*args, str(d / "r.html"))
                html = (d / "r.html").read_text(encoding="utf-8")
                self.assertEqual(codigo, 1)
                json.loads(salida)
                self.assertIn("data:audio/mpeg;base64,YWJj", html)
                self.assertIn("&lt;b&gt;", html)
                self.assertNotIn("<b>diez", html)
                with mock.patch("vozfiel.reporte.TOPE", 1):
                    corre(*args, str(d / "r.html"))
                self.assertIn('src="voz%201.mp3"', (d / "r.html").read_text(encoding="utf-8"))
            with mock.patch.object(cli, "transcribir", side_effect=AssertionError("no debe escuchar")):
                self.assertEqual(corre(*args, str(d / "g.txt"))[0], 2)
                self.assertEqual(corre(*args, str(d / "nada" / "r.html"))[0], 2)


if __name__ == "__main__":
    unittest.main()
