
import unittest

from conectores.atletismo import (
    identificar_modalidad,
    normalizar_resultado,
from conectores.fuentes import normalizar_fuente
)


class TestConectorAtletismo(unittest.TestCase):
    def test_fuente_valida(self):
        fuente = normalizar_fuente({
            "deporte_clave": "atletismo",
            "nombre": "Universidad de prueba",
            "tipo": "universidad",
            "url_base": "https://example.com",
            "prioridad": 1,
        })

        self.assertEqual(fuente["deporte_clave"], "atletismo")
        self.assertTrue(fuente["activa"])

    def test_rechazar_url_sin_https(self):
        with self.assertRaises(ValueError):
            normalizar_fuente({
                "deporte_clave": "atletismo",
                "nombre": "Fuente de prueba",
                "tipo": "universidad",
                "url_base": "http://example.com",
            })

    def test_rechazar_otro_deporte(self):
        with self.assertRaises(ValueError):
            normalizar_fuente({
                "deporte_clave": "natacion",
                "nombre": "Fuente de prueba",
                "tipo": "universidad",
            })
    def test_modalidades(self):
        self.assertEqual(
            identificar_modalidad("Indoor Track"),
            "indoor"
        )
        self.assertEqual(
            identificar_modalidad("Outdoor Track"),
            "outdoor"
        )
        self.assertEqual(
            identificar_modalidad("Cross Country"),
            "cross_country"
        )

    def test_resultado_valido(self):
        datos = {
            "modalidad": "indoor",
            "temporada": "2026-2027",
            "fecha": "2026-12-05",
            "competicion": "NCAA Season Opener",
            "prueba": "Mile",
            "marca": "4:12.50",
            "puesto": 3,
            "fuente": "Universidad",
            "url_fuente": "https://example.com/resultado"
        }

        resultado = normalizar_resultado(datos)

        self.assertEqual(
            resultado["deporte_clave"],
            "atletismo"
        )
        self.assertEqual(resultado["modalidad"], "indoor")
        self.assertTrue(resultado["fingerprint"])

    def test_mismo_resultado_mismo_fingerprint(self):
        datos = {
            "modalidad": "cross_country",
            "temporada": "2026-2027",
            "prueba": "8K",
            "marca": "25:30.00",
            "fuente": "Universidad"
        }

        primero = normalizar_resultado(datos)
        segundo = normalizar_resultado(datos)

        self.assertEqual(
            primero["fingerprint"],
            segundo["fingerprint"]
        )

    def test_rechazar_modalidad_desconocida(self):
        datos = {
            "modalidad": "natacion",
            "temporada": "2026-2027",
            "fuente": "Universidad"
        }

        with self.assertRaises(ValueError):
            normalizar_resultado(datos)

    def test_modalidades_distintas_fingerprint_distinto(self):
        base = {
            "temporada": "2026-2027",
            "fecha": "2026-12-05",
            "competicion": "Test Meet",
            "prueba": "Mile",
            "marca": "4:12.50",
            "puesto": 3,
            "fuente": "Universidad",
        }

        indoor = normalizar_resultado({
            **base,
            "modalidad": "indoor",
        })

        outdoor = normalizar_resultado({
            **base,
            "modalidad": "outdoor",
        })

        self.assertNotEqual(
            indoor["fingerprint"],
            outdoor["fingerprint"]
        )
if __name__ == "__main__":
    unittest.main(verbosity=2)
