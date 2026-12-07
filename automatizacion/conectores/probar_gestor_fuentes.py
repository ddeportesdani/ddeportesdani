
import unittest
from unittest.mock import patch

from automatizacion.conectores.gestor_fuentes import (
    filtrar_fuentes_wagner,
    separar_fuentes_por_tipo,
    obtener_fuentes_wagner,
)


FUENTES_PRUEBA = [
    {
        "nombre": "Wagner - Plantilla masculina",
        "tipo": "universidad",
        "activa": False,
    },
    {
        "nombre": "Wagner - Plantilla femenina",
        "tipo": "universidad",
        "activa": True,
    },
    {
        "nombre": "Wagner - Calendario masculino",
        "tipo": "calendario",
        "activa": False,
    },
    {
        "nombre": "Wagner - Calendario femenino",
        "tipo": "calendario",
        "activa": True,
    },
    {
        "nombre": "Otra universidad",
        "tipo": "universidad",
        "activa": True,
    },
]


class PruebasGestorFuentes(unittest.TestCase):

    def test_filtrar_todas_las_fuentes_wagner(self):
        resultado = filtrar_fuentes_wagner(
            FUENTES_PRUEBA,
            solo_activas=False,
        )

        self.assertEqual(len(resultado), 4)

    def test_filtrar_solo_activas(self):
        resultado = filtrar_fuentes_wagner(
            FUENTES_PRUEBA,
            solo_activas=True,
        )

        self.assertEqual(len(resultado), 2)

    def test_separar_por_tipo(self):
        resultado = separar_fuentes_por_tipo(FUENTES_PRUEBA)

        self.assertEqual(len(resultado["universidad"]), 3)
        self.assertEqual(len(resultado["calendario"]), 2)

    @patch(
        "automatizacion.conectores.gestor_fuentes.obtener_fuentes"
    )
    def test_consultar_supabase(self, obtener_mock):
        obtener_mock.return_value = FUENTES_PRUEBA

        resultado = obtener_fuentes_wagner(
            solo_activas=False
        )

        self.assertEqual(len(resultado), 4)
        obtener_mock.assert_called_once_with("atletismo")

    
    @patch(
        "automatizacion.conectores.gestor_fuentes.obtener_fuentes"
    )
    def test_sin_fuentes_activas(self, obtener_mock):
        fuentes_desactivadas = [
            {
                **fuente,
                "activa": False,
            }
            for fuente in FUENTES_PRUEBA
        ]

        obtener_mock.return_value = fuentes_desactivadas

        resultado = obtener_fuentes_wagner()

        self.assertEqual(resultado, [])


if __name__ == "__main__":
    unittest.main()
