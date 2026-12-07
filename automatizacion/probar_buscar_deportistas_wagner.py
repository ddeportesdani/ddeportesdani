
import unittest

from conectores.buscar_deportistas_wagner import (
    normalizar_nombre,
    buscar_deportistas_wagner,
)


class TestBuscarDeportistasWagner(unittest.TestCase):

    def setUp(self):
        self.atletas = [
            {"nombre": "Álvaro García"},
            {"nombre": "Lucía Fernández"},
            {"nombre": "Carlos López"},
        ]

        self.registros = [
            {
                "id": 101,
                "nombre": "Alvaro",
                "apellido": "Garcia",
                "universidad": "Wagner College",
                "deporte": "Atletismo",
            },
            {
                "id": 102,
                "nombre": "Lucia",
                "apellido": "Fernandez",
                "universidad": "Wagner College",
                "deporte": "Atletismo",
            },
        ]

    def test_normalizar_nombre(self):
        self.assertEqual(
            normalizar_nombre("Álvaro García"),
            "alvaro garcia",
        )

    def test_coincidencia_exacta(self):
        resultados = buscar_deportistas_wagner(
            [self.atletas[0]],
            self.registros,
        )

        self.assertEqual(
            resultados[0]["estado"],
            "coincidencia_exacta",
        )
        self.assertEqual(resultados[0]["deportista_id"], 101)

    def test_sin_coincidencia(self):
        resultados = buscar_deportistas_wagner(
            [self.atletas[2]],
            self.registros,
        )

        self.assertEqual(
            resultados[0]["estado"],
            "sin_coincidencia",
        )

    def test_coincidencia_ambigua(self):
        registros = self.registros + [
            {
                "id": 103,
                "nombre": "Alvaro",
                "apellido": "Garcia",
                "universidad": "Wagner College",
                "deporte": "Atletismo",
            }
        ]

        resultados = buscar_deportistas_wagner(
            [self.atletas[0]],
            registros,
        )

        self.assertEqual(
            resultados[0]["estado"],
            "coincidencia_ambigua",
        )
        self.assertEqual(
            resultados[0]["posibles_ids"],
            [101, 103],
        )

    def test_no_coincide_otra_universidad(self):
        registros = [
            {
                "id": 104,
                "nombre": "Alvaro",
                "apellido": "Garcia",
                "universidad": "Otra Universidad",
                "deporte": "Atletismo",
            }
        ]

        resultados = buscar_deportistas_wagner(
            [self.atletas[0]],
            registros,
        )

        self.assertEqual(
            resultados[0]["estado"],
            "sin_coincidencia",
        )


if __name__ == "__main__":
    unittest.main()
