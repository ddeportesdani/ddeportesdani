
import unittest
from unittest.mock import patch

from procesar_tfrrs import procesar_resultados_tfrrs


class PruebasProcesarTFRRS(unittest.TestCase):

    def datos_resultado(self):
        return [{
            "nombre_deportista": "Pablo García",
            "modalidad": "outdoor",
            "temporada": "2026-27",
            "prueba": "800m",
            "marca": "1:52.30",
            "puesto": 3,
            "fecha": "2026-05-10",
            "competicion": "Conference Championships",
        }]

    def deportistas(self):
        return [{
            "deportista_id": 101,
            "nombre": "Pablo García",
            "universidad": "Wagner Seahawks",
            "temporada": "2026-27",
        }]

    @patch("procesar_tfrrs.guardar_estadisticas_historial")
    @patch("procesar_tfrrs.buscar_deportistas_atletismo")
    def test_simulacion_no_guarda(self, buscar, guardar):
        buscar.return_value = self.deportistas()

        informe = procesar_resultados_tfrrs(
            self.datos_resultado(),
            "https://www.tfrrs.org/results/123",
        )

        guardar.assert_not_called()
        self.assertFalse(informe["guardado"])
        self.assertEqual(informe["modo"], "simulacion")
        self.assertEqual(informe["total_vinculados"], 1)

    @patch("procesar_tfrrs.guardar_estadisticas_historial")
    @patch("procesar_tfrrs.buscar_deportistas_atletismo")
    def test_guardado_real_autorizado(self, buscar, guardar):
        buscar.return_value = self.deportistas()
        guardar.return_value = [{"id": 1}]

        informe = procesar_resultados_tfrrs(
            self.datos_resultado(),
            "https://www.tfrrs.org/results/123",
            guardar=True,
        )

        guardar.assert_called_once()
        self.assertTrue(informe["guardado"])
        self.assertEqual(informe["modo"], "real")
        self.assertEqual(informe["resultados_guardados"], 1)

    @patch("procesar_tfrrs.guardar_estadisticas_historial")
    @patch("procesar_tfrrs.buscar_deportistas_atletismo")
    def test_no_guarda_sin_coincidencia(self, buscar, guardar):
        buscar.return_value = []

        informe = procesar_resultados_tfrrs(
            self.datos_resultado(),
            "https://www.tfrrs.org/results/123",
            guardar=True,
        )

        guardar.assert_not_called()
        self.assertEqual(informe["total_vinculados"], 0)

    @patch("procesar_tfrrs.guardar_estadisticas_historial")
    @patch("procesar_tfrrs.buscar_deportistas_atletismo")
    def test_no_guarda_coincidencias_ambiguas(self, buscar, guardar):
        buscar.return_value = [
            self.deportistas()[0],
            self.deportistas()[0],
        ]

        informe = procesar_resultados_tfrrs(
            self.datos_resultado(),
            "https://www.tfrrs.org/results/123",
            guardar=True,
        )

        guardar.assert_not_called()
        self.assertEqual(informe["total_ambiguos"], 1)
        self.assertEqual(informe["total_vinculados"], 0)


if __name__ == "__main__":
    unittest.main()
