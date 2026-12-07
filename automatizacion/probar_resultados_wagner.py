
import unittest

from automatizacion.conectores.resultados_wagner import (
    normalizar_resultado,
    normalizar_lote,
    generar_fingerprint,
)


RESULTADO_PRUEBA = {
    "deportista_id": 1495,
    "modalidad": "cross_country",
    "temporada": "2026-2027",
    "fecha": "2026-10-17",
    "competicion": "Connecticut College Invitational",
    "prueba": "8K",
    "marca": "26:18.7",
    "puesto": 12,
    "fuente": "Universidad",
    "url_fuente": "https://example.com/resultados",
}


class PruebasResultadosWagner(unittest.TestCase):

    def test_resultado_valido(self):
        resultado = normalizar_resultado(RESULTADO_PRUEBA)

        self.assertEqual(resultado["deporte_clave"], "atletismo")
        self.assertEqual(resultado["modalidad"], "cross_country")
        self.assertEqual(resultado["marca"], "26:18.7")
        self.assertTrue(resultado["fingerprint"])

    def test_modalidades_validas(self):
        for modalidad in ("cross_country", "indoor", "outdoor"):
            datos = {
                **RESULTADO_PRUEBA,
                "modalidad": modalidad,
            }

            resultado = normalizar_resultado(datos)

            self.assertEqual(resultado["modalidad"], modalidad)

    def test_rechazar_modalidad_desconocida(self):
        datos = {
            **RESULTADO_PRUEBA,
            "modalidad": "natacion",
        }

        with self.assertRaises(ValueError):
            normalizar_resultado(datos)

    def test_rechazar_id_invalido(self):
        datos = {
            **RESULTADO_PRUEBA,
            "deportista_id": -1,
        }

        with self.assertRaises(ValueError):
            normalizar_resultado(datos)

    def test_rechazar_fecha_invalida(self):
        datos = {
            **RESULTADO_PRUEBA,
            "fecha": "17/10/2026",
        }

        with self.assertRaises(ValueError):
            normalizar_resultado(datos)

    def test_rechazar_puesto_invalido(self):
        datos = {
            **RESULTADO_PRUEBA,
            "puesto": 0,
        }

        with self.assertRaises(ValueError):
            normalizar_resultado(datos)

    def test_rechazar_falta_de_marca(self):
        datos = {
            **RESULTADO_PRUEBA,
            "marca": "",
        }

        with self.assertRaises(ValueError):
            normalizar_resultado(datos)

    def test_rechazar_fuente_sin_https(self):
        datos = {
            **RESULTADO_PRUEBA,
            "url_fuente": "http://example.com",
        }

        with self.assertRaises(ValueError):
            normalizar_resultado(datos)

    def test_fingerprint_estable(self):
        resultado = normalizar_resultado(RESULTADO_PRUEBA)

        self.assertEqual(
            resultado["fingerprint"],
            generar_fingerprint(resultado),
        )

    def test_fingerprint_diferente_por_modalidad(self):
        indoor = normalizar_resultado({
            **RESULTADO_PRUEBA,
            "modalidad": "indoor",
        })

        outdoor = normalizar_resultado({
            **RESULTADO_PRUEBA,
            "modalidad": "outdoor",
        })

        self.assertNotEqual(
            indoor["fingerprint"],
            outdoor["fingerprint"],
        )

    def test_normalizar_lote(self):
        resultados = [
            RESULTADO_PRUEBA,
            {
                **RESULTADO_PRUEBA,
                "modalidad": "desconocida",
            },
        ]

        validos, rechazados = normalizar_lote(resultados)

        self.assertEqual(len(validos), 1)
        self.assertEqual(len(rechazados), 1)


if __name__ == "__main__":
    unittest.main()
