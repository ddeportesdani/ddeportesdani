
import unittest
from unittest.mock import patch, Mock

from conectores.supabase import obtener_deportistas_wagner


class TestConexionDeportistasWagner(unittest.TestCase):

    @patch("conectores.supabase.requests.get")
    def test_consulta_deportistas(self, mock_get):
        respuesta = Mock()
        respuesta.json.return_value = [
            {
                "id": 101,
                "nombre": "Alvaro",
                "apellido": "Garcia",
                "universidad": "Wagner College",
                "deporte": "Atletismo",
                "temporada": "2026-2027",
            }
        ]

        mock_get.return_value = respuesta

        resultado = obtener_deportistas_wagner()

        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0]["id"], 101)
        mock_get.assert_called_once()

    @patch("conectores.supabase.requests.get")
    def test_error_supabase(self, mock_get):
        respuesta = Mock()
        respuesta.raise_for_status.side_effect = Exception(
            "Error de conexión"
        )
        mock_get.return_value = respuesta

        with self.assertRaises(Exception):
            obtener_deportistas_wagner()


if __name__ == "__main__":
    unittest.main()
