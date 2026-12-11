
import unittest
from bs4 import BeautifulSoup

from conectores.extraer_resultados_tfrrs import (
    extraer_filas_tabla,
    convertir_fecha,
    convertir_puesto,
    calcular_temporada,
    extraer_ronda,
    seleccionar_competiciones_recientes,
)


URL_PRUEBA = (
    "https://www.tfrrs.org/athletes/8935128/"
    "St_Johns_NY/Naiara_Garcia_Moreno"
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
        self.assertEqual(
            calcular_temporada("2026-10-30"),
            "2026-27"
        )

        self.assertEqual(
            calcular_temporada("2026-04-03"),
            "2025-26"
        )

        self.assertEqual(
            calcular_temporada("2025-04-04"),
            "2024-25"
        )

    def test_extraer_ronda(self):
        self.assertEqual(extraer_ronda("1st (F)"), "F")
        self.assertEqual(extraer_ronda("6th (P)"), "P")
        self.assertIsNone(extraer_ronda("42nd"))

    def test_extraer_resultado_outdoor(self):
        html = """
        <table>
            <tr>
                <td>2026 BIG EAST Outdoor Track & Field Championships May 14, 2026</td>
            </tr>
            <tr><td>800</td><td>2:03.81</td><td>3rd</td></tr>
            <tr><td>(F)</td></tr>
        </table>
        """

        soup = BeautifulSoup(html, "html.parser")

        resultados = extraer_filas_tabla(
            soup.find("table"),
            URL_PRUEBA,
        )

        self.assertEqual(len(resultados), 1)
        self.assertEqual(resultados[0]["prueba"], "800")
        self.assertEqual(resultados[0]["marca"], "2:03.81")
        self.assertEqual(resultados[0]["puesto"], 3)
        self.assertEqual(resultados[0]["fecha"], "2026-05-14")
        self.assertEqual(
            resultados[0]["datos_extra"]["ronda"],
            "F"
        )
        self.assertEqual(resultados[0]["modalidad"], "outdoor")

    def test_extraer_varias_pruebas(self):
        html = """
        <table>
            <tr>
                <td>2026 Outdoor Championships May 14, 2026</td>
            </tr>
            <tr><td>800</td><td>2:03.81</td><td>3rd</td></tr>
            <tr><td>1500</td><td>4:21.50</td><td>2nd</td></tr>
            <tr><td>5000</td><td>16:45.20</td><td>1st</td></tr>
        </table>
        """

        soup = BeautifulSoup(html, "html.parser")

        resultados = extraer_filas_tabla(
            soup.find("table"),
            URL_PRUEBA,
        )

        self.assertEqual(len(resultados), 3)

        pruebas = {
            resultado["prueba"]
            for resultado in resultados
        }

        self.assertEqual(
            pruebas,
            {"800", "1500", "5000"}
        )

    def test_conservar_dos_rondas(self):
        html = """
        <table>
            <tr>
                <td>2026 Outdoor Championships May 14, 2026</td>
            </tr>
            <tr><td>800</td><td>2:04.10</td><td>6th (P)</td></tr>
            <tr><td>800</td><td>2:03.81</td><td>3rd (F)</td></tr>
        </table>
        """

        soup = BeautifulSoup(html, "html.parser")

        resultados = extraer_filas_tabla(
            soup.find("table"),
            URL_PRUEBA,
        )

        self.assertEqual(len(resultados), 2)

        rondas = {
            resultado["datos_extra"]["ronda"]
            for resultado in resultados
        }

        self.assertEqual(rondas, {"P", "F"})

    def test_seleccionar_cinco_competiciones_completas(self):
        resultados = []

        for dia in range(1, 8):
            resultados.extend([
                {
                    "fecha": f"2026-10-{dia:02d}",
                    "competicion": f"Competition {dia}",
                    "prueba": "800",
                    "marca": f"2:0{dia}.00",
                    "puesto": 1,
                },
                {
                    "fecha": f"2026-10-{dia:02d}",
                    "competicion": f"Competition {dia}",
                    "prueba": "1500",
                    "marca": f"4:0{dia}.00",
                    "puesto": 2,
                },
            ])

        seleccionados = seleccionar_competiciones_recientes(
            resultados,
            limite=5,
        )

        competiciones = {
            (
                resultado["fecha"],
                resultado["competicion"],
            )
            for resultado in seleccionados
        }

        self.assertEqual(len(competiciones), 5)
        self.assertEqual(len(seleccionados), 10)

        for competicion in competiciones:
            pruebas = [
                resultado
                for resultado in seleccionados
                if (
                    resultado["fecha"],
                    resultado["competicion"],
                ) == competicion
            ]

            self.assertEqual(len(pruebas), 2)


if __name__ == "__main__":
    unittest.main()
