
import unittest
from bs4 import BeautifulSoup

from conectores.extraer_resultados_tfrrs import (
    extraer_filas_tabla,
    convertir_fecha,
    convertir_puesto,
    calcular_temporada,
    extraer_ronda,
)


class PruebasExtractorResultadosTFRRS(unittest.TestCase):

    def test_convertir_fecha(self):
        self.assertEqual(
            convertir_fecha("Oct 30, 2026"),
            "2026-10-30"
        )
    def test_convertir_fecha_intervalo(self):
        self.assertEqual(
            convertir_fecha("May 27-30, 2026"),
            "2026-05-27"
        )
        self.assertEqual(
            convertir_fecha("May 14-16, 2026"),
            "2026-05-14"
        )
    def test_convertir_puesto(self):
        self.assertEqual(convertir_puesto("42nd"), 42)
        self.assertEqual(convertir_puesto("1st"), 1)
        self.assertIsNone(convertir_puesto(""))

    def test_calcular_temporada(self):
        self.assertEqual(calcular_temporada("2026-10-30"), "2026-27")
        self.assertEqual(calcular_temporada("2026-04-03"), "2025-26")
        self.assertEqual(calcular_temporada("2025-04-04"), "2024-25")

    def test_extraer_ronda(self):
        self.assertEqual(extraer_ronda("1st (F)"), "F")
        self.assertEqual(extraer_ronda("6th (P)"), "P")
        self.assertIsNone(extraer_ronda("42nd"))

    def test_extraer_resultado_outdoor(self):
        html = """
        <table>
            <tr><td>2026 BIG EAST Outdoor Track & Field Championships May 14, 2026</td></tr>
            <tr><td>800</td><td>2:03.81</td><td>3rd</td></tr>
            <tr><td>(F)</td></tr>
        </table>
        """

        soup = BeautifulSoup(html, "html.parser")

        resultados = extraer_filas_tabla(
            soup.find("table"),
            "https://www.tfrrs.org/athletes/8935128/St_Johns_NY/Naiara_Garcia_Moreno",
        )

        self.assertEqual(len(resultados), 1)
        self.assertEqual(resultados[0]["prueba"], "800")
        self.assertEqual(resultados[0]["marca"], "2:03.81")
        self.assertEqual(resultados[0]["puesto"], 3)
        self.assertEqual(resultados[0]["fecha"], "2026-05-14")
        self.assertEqual(resultados[0]["datos_extra"]["ronda"], "F")
        self.assertEqual(resultados[0]["modalidad"], "outdoor")


if __name__ == "__main__":
    unittest.main()
