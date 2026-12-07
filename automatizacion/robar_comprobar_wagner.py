
import unittest
from unittest.mock import Mock, patch

from automatizacion.comprobar_wagner import verificar_url


class PruebasComprobarWagner(unittest.TestCase):

    @patch("automatizacion.comprobar_wagner.requests.head")
    def test_url_accesible(self, head_mock):
        respuesta = Mock()
        respuesta.ok = True
        respuesta.status_code = 200
        respuesta.headers = {
            "Content-Type": "text/html"
        }

        head_mock.return_value = respuesta

        resultado = verificar_url(
            "https://wagnerathletics.com/sports/mens-track-and-field/roster"
        )

        self.assertEqual(resultado["estado"], "Accesible")
        self.assertEqual(resultado["codigo"], 200)
        self.assertEqual(resultado["contenido"], "text/html")

    @patch("automatizacion.comprobar_wagner.requests.head")
    def test_error_http(self, head_mock):
        respuesta = Mock()
        respuesta.ok = False
        respuesta.status_code = 404
        respuesta.headers = {}

        head_mock.return_value = respuesta

        resultado = verificar_url(
            "https://wagnerathletics.com/pagina-inexistente"
        )

        self.assertEqual(
            resultado["estado"],
            "Respuesta HTTP no satisfactoria",
        )
        self.assertEqual(resultado["codigo"], 404)

    @patch("automatizacion.comprobar_wagner.requests.head")
    def test_error_conexion(self, head_mock):
        import requests

        head_mock.side_effect = requests.Timeout()

        resultado = verificar_url(
            "https://wagnerathletics.com/sports/mens-track-and-field/roster"
        )

        self.assertIn("Error de conexión", resultado["estado"])

    @patch("automatizacion.comprobar_wagner.requests.head")
    def test_no_permitir_otro_dominio(self, head_mock):
        resultado = verificar_url(
            "https://example.com/roster"
        )

        self.assertEqual(resultado["estado"], "Dominio no permitido")
        head_mock.assert_not_called()

    @patch("automatizacion.comprobar_wagner.requests.head")
    def test_rechazar_http(self, head_mock):
        resultado = verificar_url(
            "http://wagnerathletics.com/roster"
        )

        self.assertEqual(resultado["estado"], "URL no válida")
        head_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
