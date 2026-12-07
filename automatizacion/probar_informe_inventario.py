
import unittest
from unittest.mock import patch
from io import StringIO
from contextlib import redirect_stdout

from informe_inventario import mostrar_informe


class PruebasInformeInventario(unittest.TestCase):

    @patch("informe_inventario.generar_inventario_supabase")
    def test_generar_informe(self, generar_inventario):

        generar_inventario.return_value = {
            "total_combinaciones": 2,
            "total_universidades": 1,
            "total_deportes": 2,
            "total_deportistas": 3,
            "universidades": {
                "wagner": {
                    "nombre": "Wagner Seahawks",
                    "total_deportistas": 3,
                    "deportes": {},
                }
            },
            "deportes": {
                "atletismo": {
                    "nombre": "Atletismo",
                    "total_deportistas": 2,
                    "universidades": ["wagner"],
                },
                "waterpolo": {
                    "nombre": "Waterpolo",
                    "total_deportistas": 1,
                    "universidades": ["wagner"],
                },
            },
            "combinados": [],
        }

        salida = StringIO()

        with redirect_stdout(salida):
            mostrar_informe()

        texto = salida.getvalue()

        self.assertIn("Wagner Seahawks", texto)
        self.assertIn("Atletismo", texto)
        self.assertIn("Waterpolo", texto)
        self.assertIn("Deportistas: 3", texto)

        generar_inventario.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
