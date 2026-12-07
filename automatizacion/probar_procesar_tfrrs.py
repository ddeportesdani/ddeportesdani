
import unittest
from unittest.mock import patch

from conectores.procesar_tfrrs import procesar_resultados_tfrrs


class PruebasProcesarTFRRS(unittest.TestCase):

    @patch("conectores.procesar_tfrrs.buscar_deportistas_atletismo")
    def test_proceso_completo(self, buscar):
        buscar.return_value = [
            {
                "deportista_id": 101,
                "nombre": "Pablo García",
                "universidad": "Wagner Seahawks",
                "temporada": "2026-27",
            }
        ]

        resultados = [
            {
                "nombre_deportista": "Pablo García",
                "modalidad": "outdoor",
                "temporada": "2026-27",
                "prueba": "800m",
                "marca": "1:52.30",
                "puesto": 3,
                "fecha": "2026-05-10",
                "competicion": "Conference Championships",
            }
        ]

        informe = procesar_resultados_tfrrs(
            resultados,
            "https://www.tfrrs.org/results/123",
        )

        self.assertEqual(informe["total_recibidos"], 1)
        self.assertEqual(informe["total_validos"], 1)
        self.assertEqual(informe["total_vinculados"], 1)
        self.assertEqual(informe["total_ambiguos"], 0)

        atleta = informe["resultados_vinculados"][0]

        self.assertEqual(atleta["deportista_id"], 101)
        self.assertEqual(atleta["marca"], "1:52.30")
        self.assertEqual(atleta["fuente"], "TFRRS")

        buscar.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
