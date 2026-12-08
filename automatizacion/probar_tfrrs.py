
import unittest

from conectores.tfrrs import (
    validar_url_tfrrs,
    preparar_resultados_tfrrs,
)


class PruebasTFRRS(unittest.TestCase):

    def test_aceptar_url_tfrrs(self):
        url = "https://www.tfrrs.org/results/123"
        self.assertEqual(validar_url_tfrrs(url), url)

    def test_rechazar_http(self):
        with self.assertRaises(ValueError):
            validar_url_tfrrs("http://www.tfrrs.org/results/123")

    def test_rechazar_dominio_externo(self):
        with self.assertRaises(ValueError):
            validar_url_tfrrs("https://www.ejemplo.com/resultados")

    def test_rechazar_url_vacia(self):
        with self.assertRaises(ValueError):
            validar_url_tfrrs("")

    def test_preparar_resultado(self):
        resultados = [
            {
                "modalidad": "outdoor",
                "temporada": "2026-27",
                "prueba": "800 metros",
                "marca": "1:52.30",
                "puesto": 3,
                "fecha": "2026-05-10",
                "competicion": "Conference Championships",
            }
        ]

        respuesta = preparar_resultados_tfrrs(
            resultados,
            "https://www.tfrrs.org/results/123",
        )

        self.assertEqual(respuesta["total_validos"], 1)
        self.assertEqual(respuesta["total_rechazados"], 0)

        resultado = respuesta["validos"][0]

        self.assertEqual(resultado["fuente"], "TFRRS")
        self.assertEqual(
            resultado["modalidad"],
            "track_and_field"
        )
        self.assertEqual(resultado["marca"], "1:52.30")
        self.assertTrue(resultado["fingerprint"])

    def test_rechazar_resultado_sin_temporada(self):
        resultados = [
            {
                "modalidad": "outdoor",
                "prueba": "800 metros",
                "marca": "1:52.30",
            }
        ]

        respuesta = preparar_resultados_tfrrs(
            resultados,
            "https://www.tfrrs.org/results/123",
        )

        self.assertEqual(respuesta["total_validos"], 0)
        self.assertEqual(respuesta["total_rechazados"], 1)

    def test_rechazar_lista_incorrecta(self):
        with self.assertRaises(ValueError):
            preparar_resultados_tfrrs(
                {},
                "https://www.tfrrs.org/results/123",
            )


if __name__ == "__main__":
    unittest.main()
