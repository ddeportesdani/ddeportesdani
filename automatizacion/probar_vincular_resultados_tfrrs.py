
import unittest

from conectores.vincular_resultados_tfrrs import (
    normalizar_nombre,
    vincular_resultados,
)


class PruebasVincularResultadosTFRRS(unittest.TestCase):

    def test_normalizar_nombre(self):
        self.assertEqual(
            normalizar_nombre("Álvaro García López"),
            "alvaro garcia lopez",
        )

    def test_coincidencia_exacta(self):
        resultados = [
            {"nombre_deportista": "Pablo García", "marca": "1:52.30"}
        ]

        deportistas = [
            {"deportista_id": 101, "nombre": "Pablo García"}
        ]

        resultado = vincular_resultados(resultados, deportistas)

        self.assertEqual(resultado["total_vinculados"], 1)
        self.assertEqual(
            resultado["vinculados"][0]["deportista_id"],
            101,
        )

    def test_sin_coincidencia(self):
        resultados = [
            {"nombre_deportista": "Pablo García"}
        ]

        resultado = vincular_resultados(resultados, [])

        self.assertEqual(resultado["total_sin_coincidencia"], 1)

    def test_coincidencia_ambigua(self):
        resultados = [
            {"nombre_deportista": "Pablo García"}
        ]

        deportistas = [
            {"deportista_id": 101, "nombre": "Pablo García"},
            {"deportista_id": 102, "nombre": "Pablo García"},
        ]

        resultado = vincular_resultados(resultados, deportistas)

        self.assertEqual(resultado["total_ambiguos"], 1)
        self.assertEqual(resultado["total_vinculados"], 0)


if __name__ == "__main__":
    unittest.main()
