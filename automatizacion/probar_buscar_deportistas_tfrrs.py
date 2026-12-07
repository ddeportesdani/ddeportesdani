
import unittest
from unittest.mock import patch

from conectores.buscar_deportistas_tfrrs import (
    buscar_deportistas_atletismo,
)


class PruebasBuscarDeportistasTFRRS(unittest.TestCase):

    @patch("conectores.buscar_deportistas_tfrrs.obtener_deportistas")
    def test_buscar_deportistas(self, obtener):
        obtener.return_value = [
            {
                "id": 101,
                "nombre": "Pablo",
                "apellido": "García",
                "universidad": "Wagner Seahawks",
                "temporada": "2026-27",
            },
            {
                "id": 102,
                "nombre": "Lucía",
                "apellido": "Martín",
                "universidad": "Northern Arizona",
                "temporada": "2026-27",
            },
        ]

        resultado = buscar_deportistas_atletismo()

        self.assertEqual(len(resultado), 2)
        self.assertEqual(resultado[0]["deportista_id"], 101)
        self.assertEqual(resultado[0]["nombre"], "Pablo García")
        self.assertEqual(resultado[1]["universidad"], "Northern Arizona")

        obtener.assert_called_once_with(deporte="atletismo")

    @patch("conectores.buscar_deportistas_tfrrs.obtener_deportistas")
    def test_ignorar_registros_sin_nombre(self, obtener):
        obtener.return_value = [
            {
                "id": 103,
                "nombre": None,
                "apellido": None,
                "universidad": "Wagner Seahawks",
                "temporada": "2026-27",
            }
        ]

        resultado = buscar_deportistas_atletismo()

        self.assertEqual(resultado, [])


if __name__ == "__main__":
    unittest.main()
