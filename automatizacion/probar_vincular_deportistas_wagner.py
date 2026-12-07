
import unittest
from unittest.mock import patch

from conectores.vincular_deportistas_wagner import (
    vincular_deportistas_wagner,
    generar_resumen_vinculacion,
)


class TestVincularDeportistasWagner(unittest.TestCase):

    def setUp(self):
        self.atletas = [
            {"nombre": "Alvaro Garcia"},
            {"nombre": "Lucia Fernandez"},
        ]

        self.registros = [
            {
                "id": 101,
                "nombre": "Alvaro",
                "apellido": "Garcia",
                "universidad": "Wagner College",
                "deporte": "Atletismo",
            },
            {
                "id": 102,
                "nombre": "Lucia",
                "apellido": "Fernandez",
                "universidad": "Wagner College",
                "deporte": "Atletismo",
            },
        ]

    @patch(
        "conectores.vincular_deportistas_wagner.obtener_deportistas_wagner"
    )
    def test_vinculacion_correcta(self, mock_obtener):
        mock_obtener.return_value = self.registros

        resultados = vincular_deportistas_wagner(self.atletas)

        self.assertEqual(len(resultados), 2)
        self.assertEqual(
            resultados[0]["estado"],
            "coincidencia_exacta",
        )
        self.assertEqual(resultados[0]["deportista_id"], 101)
        mock_obtener.assert_called_once()

    @patch(
        "conectores.vincular_deportistas_wagner.obtener_deportistas_wagner"
    )
    def test_lista_vacia(self, mock_obtener):
        resultados = vincular_deportistas_wagner([])

        self.assertEqual(resultados, [])
        mock_obtener.assert_not_called()

    def test_rechazar_entrada_invalida(self):
        with self.assertRaises(ValueError):
            vincular_deportistas_wagner("Alvaro Garcia")

    def test_generar_resumen(self):
        resultados = [
            {"estado": "coincidencia_exacta"},
            {"estado": "coincidencia_exacta"},
            {"estado": "coincidencia_ambigua"},
            {"estado": "sin_coincidencia"},
        ]

        resumen = generar_resumen_vinculacion(resultados)

        self.assertEqual(resumen["total"], 4)
        self.assertEqual(resumen["coincidencias_exactas"], 2)
        self.assertEqual(resumen["coincidencias_ambiguas"], 1)
        self.assertEqual(resumen["sin_coincidencia"], 1)

    def test_resumen_vacio(self):
        resumen = generar_resumen_vinculacion([])

        self.assertEqual(resumen["total"], 0)
        self.assertEqual(resumen["coincidencias_exactas"], 0)


if __name__ == "__main__":
    unittest.main()
