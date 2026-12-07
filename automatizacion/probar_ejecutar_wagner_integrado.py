
import unittest
from unittest.mock import patch

from automatizacion.ejecutar_wagner import (
    analizar_plantillas,
    descargar_y_analizar_plantillas,
)


HTML_MASCULINO = """
<html>
<body>
<li class="sidearm-roster-player">
    <div class="sidearm-roster-player-name">
        <a>Juan Pérez</a>
    </div>
    <div class="sidearm-roster-player-hometown">Madrid, Spain</div>
    <div class="sidearm-roster-player-class">Senior</div>
</li>
</body>
</html>
"""

HTML_FEMENINO = """
<html>
<body>
<li class="sidearm-roster-player">
    <div class="sidearm-roster-player-name">
        <a>María García</a>
    </div>
    <div class="sidearm-roster-player-hometown">
        Valencia, Spain
    </div>
    <div class="sidearm-roster-player-class">Junior</div>
</li>
</body>
</html>
"""


class TestIntegracionWagner(unittest.TestCase):

    def test_analizar_dos_plantillas(self):
        resultado = analizar_plantillas(
            HTML_MASCULINO,
            HTML_FEMENINO,
        )

        self.assertEqual(resultado["total_detectados"], 2)
        self.assertEqual(resultado["total_espanoles"], 2)

    def test_bloquear_integracion_sin_autorizacion(self):
        with self.assertRaises(PermissionError):
            descargar_y_analizar_plantillas(
                autorizado=False
            )

    @patch(
        "automatizacion.ejecutar_wagner.descargar_html"
    )
    def test_descargar_y_analizar_ambas_plantillas(
        self,
        descargar,
    ):
        descargar.side_effect = [
            HTML_MASCULINO,
            HTML_FEMENINO,
        ]

        resultado = descargar_y_analizar_plantillas(
            autorizado=True
        )

        self.assertEqual(resultado["total_detectados"], 2)
        self.assertEqual(resultado["total_espanoles"], 2)
        self.assertEqual(descargar.call_count, 2)

    @patch(
        "automatizacion.ejecutar_wagner.descargar_html"
    )
    def test_error_al_descargar_primera_plantilla(
        self,
        descargar,
    ):
        descargar.side_effect = ConnectionError(
            "Error de conexión"
        )

        with self.assertRaises(ConnectionError):
            descargar_y_analizar_plantillas(
                autorizado=True
            )

    @patch(
        "automatizacion.ejecutar_wagner.descargar_html"
    )
    def test_error_al_descargar_segunda_plantilla(
        self,
        descargar,
    ):
        descargar.side_effect = [
            HTML_MASCULINO,
            ConnectionError("Error de conexión"),
        ]

        with self.assertRaises(ConnectionError):
            descargar_y_analizar_plantillas(
                autorizado=True
            )

    @patch(
        "automatizacion.ejecutar_wagner.descargar_html"
    )
    def test_rechazar_respuesta_vacia(
        self,
        descargar,
    ):
        descargar.side_effect = [
            "",
            HTML_FEMENINO,
        ]

        with self.assertRaises(ValueError):
            descargar_y_analizar_plantillas(
                autorizado=True
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
