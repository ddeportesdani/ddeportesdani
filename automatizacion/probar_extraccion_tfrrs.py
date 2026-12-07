
import unittest
from unittest.mock import Mock, patch

from conectores.tfrrs import descargar_pagina_tfrrs


class PruebasExtraccionTFRRS(unittest.TestCase):

    @patch("conectores.tfrrs.requests.get")
    def test_descargar_perfil(self, mock_get):
        respuesta = Mock()
        respuesta.text = """
        <html>
            <head><title>Naiara Garcia Moreno</title></head>
            <body>
                <h1>Naiara Garcia Moreno</h1>
                <table>
                    <tr><th>Event</th><th>Mark</th></tr>
                    <tr><td>800m</td><td>2:10.50</td></tr>
                </table>
            </body>
        </html>
        """
        respuesta.raise_for_status.return_value = None
        mock_get.return_value = respuesta

        pagina = descargar_pagina_tfrrs(
            "https://www.tfrrs.org/athletes/8935128/St_Johns_NY/Naiara_Garcia_Moreno"
        )

        self.assertIn("Naiara Garcia Moreno", pagina["titulo"])
        self.assertIn("2:10.50", pagina["texto"])
        mock_get.assert_called_once()

    @patch("conectores.tfrrs.requests.get")
    def test_rechazar_pagina_vacia(self, mock_get):
        respuesta = Mock()
        respuesta.text = " "
        respuesta.raise_for_status.return_value = None
        mock_get.return_value = respuesta

        with self.assertRaises(ValueError):
            descargar_pagina_tfrrs(
                "https://www.tfrrs.org/athletes/8935128/St_Johns_NY/Naiara_Garcia_Moreno"
            )


if __name__ == "__main__":
    unittest.main()
