
import unittest
from unittest.mock import Mock, patch

from automatizacion.conectores.descargar_plantillas import (
    validar_url_plantilla,
    descargar_html,
)


class TestDescargarPlantillas(unittest.TestCase):

    def test_aceptar_url_wagner(self):
        url = "https://wagnerathletics.com/sports/mens-track-and-field/roster"
        self.assertEqual(validar_url_plantilla(url), url)

    def test_rechazar_http(self):
        with self.assertRaises(ValueError):
            validar_url_plantilla("http://wagnerathletics.com/roster")

    def test_rechazar_dominio_desconocido(self):
        with self.assertRaises(ValueError):
            validar_url_plantilla("https://example.com/roster")

    def test_rechazar_url_vacia(self):
        with self.assertRaises(ValueError):
            validar_url_plantilla("")

    def test_bloquear_descarga_sin_autorizacion(self):
        with self.assertRaises(PermissionError):
            descargar_html(
                "https://wagnerathletics.com/roster"
            )

    @patch(
        "automatizacion.conectores.descargar_plantillas.requests.get"
    )
    def test_descargar_html_autorizado(self, peticion):
        respuesta = Mock()
        respuesta.text = "<html>Plantilla de prueba</html>"
        peticion.return_value = respuesta

        html = descargar_html(
            "https://wagnerathletics.com/roster",
            autorizado=True,
        )

        self.assertEqual(html, respuesta.text)
        peticion.assert_called_once()

    @patch(
        "automatizacion.conectores.descargar_plantillas.requests.get"
    )
    def test_rechazar_html_vacio(self, peticion):
        respuesta = Mock()
        respuesta.text = "   "
        peticion.return_value = respuesta

        with self.assertRaises(ValueError):
            descargar_html(
                "https://wagnerathletics.com/roster",
                autorizado=True,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
