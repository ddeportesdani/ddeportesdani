
import unittest
from unittest.mock import patch

from conectores.inventario_general import (
    normalizar_texto,
    es_deporte_compuesto,
    construir_inventario,
    generar_resumen,
    generar_inventario_supabase,
)


class PruebasInventarioGeneral(unittest.TestCase):

    def test_normalizar_mayusculas_y_acentos(self):
        self.assertEqual(normalizar_texto("ATLETISMO"), "atletismo")
        self.assertEqual(normalizar_texto("Natación"), "natacion")

    def test_detectar_deportes_compuestos(self):
        self.assertTrue(es_deporte_compuesto("atletismo + triatlón"))
        self.assertTrue(es_deporte_compuesto("Waterpolo & Natación"))
        self.assertTrue(es_deporte_compuesto("tenis y fútbol"))
        self.assertFalse(es_deporte_compuesto("atletismo"))

    def test_agrupar_registros_ya_agrupados(self):
        registros = [
            {"universidad": "Wagner Seahawks", "deporte": "atletismo", "deportistas": 7},
            {"universidad": "Wagner Seahawks", "deporte": "Atletismo", "deportistas": 2},
            {"universidad": "Wagner Seahawks", "deporte": "waterpolo", "deportistas": 4},
        ]

        resultado = construir_inventario(registros)

        self.assertEqual(resultado["total_universidades"], 1)
        self.assertEqual(resultado["total_deportes"], 2)
        self.assertEqual(resultado["total_combinaciones"], 2)
        self.assertEqual(resultado["total_deportistas"], 13)
        self.assertEqual(
            resultado["universidades"]["wagner seahawks"]["deportes"]["atletismo"],
            9,
        )

    def test_contar_registros_individuales(self):
        registros = [
            {"id": 1, "universidad": "Wagner Seahawks", "deporte": "atletismo"},
            {"id": 2, "universidad": "Wagner Seahawks", "deporte": "atletismo"},
            {"id": 3, "universidad": "Wagner Seahawks", "deporte": "waterpolo"},
        ]

        resultado = construir_inventario(registros)

        self.assertEqual(resultado["total_combinaciones"], 2)
        self.assertEqual(resultado["total_deportistas"], 3)

    def test_no_mezclar_football_y_futbol(self):
        registros = [
            {"universidad": "Marshall Thundering Herd", "deporte": "football"},
            {"universidad": "Marshall Thundering Herd", "deporte": "fútbol"},
        ]

        resultado = construir_inventario(registros)

        self.assertEqual(resultado["total_deportes"], 2)

    def test_identificar_combinados(self):
        registros = [
            {"universidad": "Wagner Seahawks", "deporte": "atletismo y triatlón"},
        ]

        resultado = construir_inventario(registros)

        self.assertEqual(len(resultado["combinados"]), 1)

    def test_ignorar_registros_incompletos(self):
        registros = [
            {"universidad": "", "deporte": "atletismo"},
            {"universidad": "Wagner Seahawks", "deporte": "atletismo"},
        ]

        resultado = construir_inventario(registros)

        self.assertEqual(resultado["total_universidades"], 1)

    def test_rechazar_cantidades_negativas(self):
        registros = [
            {"universidad": "Wagner Seahawks", "deporte": "atletismo", "deportistas": -1},
        ]

        with self.assertRaises(ValueError):
            construir_inventario(registros)

    def test_generar_resumen(self):
        inventario = construir_inventario([
            {"universidad": "Wagner Seahawks", "deporte": "atletismo"},
        ])

        resumen = generar_resumen(inventario)

        self.assertEqual(resumen["total_combinaciones"], 1)
        self.assertEqual(resumen["total_deportistas"], 1)

    @patch(
        "automatizacion.conectores.supabase.obtener_registros_inventario"
    )
    def test_generar_inventario_supabase(self, obtener):
        obtener.return_value = [
            {"id": 1, "universidad": "Wagner Seahawks", "deporte": "atletismo"},
            {"id": 2, "universidad": "Wagner Seahawks", "deporte": "waterpolo"},
        ]

        resultado = generar_inventario_supabase()

        self.assertEqual(resultado["total_combinaciones"], 2)
        self.assertEqual(resultado["total_deportistas"], 2)
        obtener.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
