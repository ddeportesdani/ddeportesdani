
import unittest
from unittest.mock import patch

from automatizacion.ejecutar_wagner import (
    generar_informe_desde_supabase,
)


HTML_MASCULINO = """
<html>
<li class="sidearm-roster-player">
    <div class="sidearm-roster-player-name">
        <a>Juan Pérez</a>
    </div>
    <div class="sidearm-roster-player-hometown">
        Madrid, Spain
    </div>
    <div class="sidearm-roster-player-class">Senior</div>
</li>
</html>
"""

HTML_FEMENINO = """
<html>
<li class="sidearm-roster-player">
    <div class="sidearm-roster-player-name">
        <a>María García</a>
    </div>
    <div class="sidearm-roster-player-hometown">
        Valencia, Spain
    </div>
    <div class="sidearm-roster-player-class">Junior</div>
</li>
</html>
"""


class TestInformeSupabaseWagner(unittest.TestCase):

    @patch(
        "automatizacion.ejecutar_wagner.obtener_deportistas_wagner"
    )
    def test_consultar_supabase(
        self,
        obtener_deportistas,
    ):
        obtener_deportistas.return_value = [
            {
                "id": 100,
                "nombre": "Juan",
                "apellido": "Pérez",
                "universidad": "Wagner",
                "deporte": "atletismo",
                "temporada": "2026-2027",
            }
        ]

        informe = generar_informe_desde_supabase(
            HTML_MASCULINO,
            HTML_FEMENINO,
        )

        obtener_deportistas.assert_called_once()

        self.assertEqual(
            informe["analisis"]["total_espanoles"],
            2,
        )

        self.assertEqual(
            informe["resumen"]["coincidencias_exactas"],
            1,
        )

    @patch(
        "automatizacion.ejecutar_wagner.obtener_deportistas_wagner"
    )
    def test_supabase_sin_registros(
        self,
        obtener_deportistas,
    ):
        obtener_deportistas.return_value = []

        informe = generar_informe_desde_supabase(
            HTML_MASCULINO,
            HTML_FEMENINO,
        )

        self.assertEqual(
            informe["resumen"]["coincidencias_exactas"],
            0,
        )

        self.assertEqual(
            informe["resumen"]["sin_coincidencia"],
            2,
        )

    @patch(
        "automatizacion.ejecutar_wagner.obtener_deportistas_wagner"
    )
    def test_error_de_supabase(
        self,
        obtener_deportistas,
    ):
        obtener_deportistas.side_effect = RuntimeError(
            "Error de conexión con Supabase"
        )

        with self.assertRaises(RuntimeError):
            generar_informe_desde_supabase(
                HTML_MASCULINO,
                HTML_FEMENINO,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
