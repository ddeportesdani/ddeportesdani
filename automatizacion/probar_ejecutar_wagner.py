
import unittest
from unittest.mock import patch

from automatizacion.ejecutar_wagner import (
    preparar_plan,
    mostrar_informe,
)


class PruebasEjecutarWagner(unittest.TestCase):

    @patch("automatizacion.ejecutar_wagner.obtener_fuentes_wagner")
    def test_sin_fuentes_activas(self, obtener_mock):
        obtener_mock.return_value = []

        plan = preparar_plan()

        self.assertEqual(plan["total_fuentes"], 0)
        self.assertEqual(plan["plantillas_disponibles"], 0)
        self.assertEqual(plan["calendarios_disponibles"], 0)

    @patch("automatizacion.ejecutar_wagner.obtener_fuentes_wagner")
    def test_plan_con_cuatro_fuentes(self, obtener_mock):
        obtener_mock.return_value = [
            {
                "nombre": "Wagner - Plantilla masculina",
                "tipo": "universidad",
                "url_base": "https://example.com/masculino",
            },
            {
                "nombre": "Wagner - Plantilla femenina",
                "tipo": "universidad",
                "url_base": "https://example.com/femenino",
            },
            {
                "nombre": "Wagner - Calendario masculino",
                "tipo": "calendario",
                "url_base": "https://example.com/calendario-m",
            },
            {
                "nombre": "Wagner - Calendario femenino",
                "tipo": "calendario",
                "url_base": "https://example.com/calendario-f",
            },
        ]

        plan = preparar_plan()

        self.assertEqual(plan["total_fuentes"], 4)
        self.assertEqual(plan["plantillas_disponibles"], 2)
        self.assertEqual(plan["calendarios_disponibles"], 2)

    def test_informe_sin_fuentes(self):
        plan = {
            "total_fuentes": 0,
            "plantillas_disponibles": 0,
            "calendarios_disponibles": 0,
            "universidad": [],
            "calendario": [],
        }

        mostrar_informe(plan)


if __name__ == "__main__":
    unittest.main()
