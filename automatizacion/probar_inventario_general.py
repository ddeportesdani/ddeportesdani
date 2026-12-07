
import unittest

from conectores.inventario_general import (
    normalizar_texto,
    es_deporte_compuesto,
    construir_inventario,
)


class PruebasInventarioGeneral(unittest.TestCase):

    def test_normalizar_mayusculas_y_acentos(self):
        self.assertEqual(
            normalizar_texto("ATLETISMO"),
            "atletismo",
        )
        self.assertEqual(
            normalizar_texto("Natación"),
            "natacion",
        )

    def test_detectar_deportes_compuestos(self):
        self.assertTrue(
            es_deporte_compuesto("atletismo + triatlón")
        )
        self.assertTrue(
            es_deporte_compuesto("Waterpolo & Natación")
        )
        self.assertTrue(
            es_deporte_compuesto("tenis y fútbol")
        )
        self.assertFalse(
            es_deporte_compuesto("atletismo")
        )

    def test_agrupar_universidades_y_deportes(self):
        registros = [
            {
                "universidad": "Wagner Seahawks",
                "deporte": "atletismo",
                "deportistas": 7,
            },
            {
                "universidad": "Wagner Seahawks",
                "deporte": "Atletismo",
                "deportistas": 2,
            },
            {
                "universidad": "Wagner Seahawks",
                "deporte": "waterpolo",
                "deportistas": 4,
            },
        ]

        resultado = construir_inventario(registros)

        self.assertEqual(
            resultado["total_universidades"], 1
        )
        self.assertEqual(
            resultado["total_deportes"], 2
        )
        self.assertEqual(
            resultado["universidades"]["wagner seahawks"]
            ["deportes"]["atletismo"],
            9,
        )

    def test_no_mezclar_football_y_futbol(self):
        registros = [
            {
                "universidad": "Marshall Thundering Herd",
                "deporte": "football",
                "deportistas": 1,
            },
            {
                "universidad": "Marshall Thundering Herd",
                "deporte": "fútbol",
                "deportistas": 5,
            },
        ]

        resultado = construir_inventario(registros)

        self.assertEqual(
            resultado["total_deportes"], 2
        )

    def test_identificar_combinados(self):
        registros = [
            {
                "universidad": "Wagner Seahawks",
                "deporte": "atletismo y triatlón",
                "deportistas": 1,
            }
        ]

        resultado = construir_inventario(registros)

        self.assertEqual(
            len(resultado["combinados"]), 1
        )

    def test_ignorar_registros_incompletos(self):
        registros = [
            {
                "universidad": "",
                "deporte": "atletismo",
                "deportistas": 1,
            },
            {
                "universidad": "Wagner Seahawks",
                "deporte": "atletismo",
                "deportistas": 2,
            },
        ]

        resultado = construir_inventario(registros)

        self.assertEqual(
            resultado["total_universidades"], 1
        )

    def test_rechazar_cantidades_negativas(self):
        registros = [
            {
                "universidad": "Wagner Seahawks",
                "deporte": "atletismo",
                "deportistas": -1,
            }
        ]

        with self.assertRaises(ValueError):
            construir_inventario(registros)


if __name__ == "__main__":
    unittest.main()
