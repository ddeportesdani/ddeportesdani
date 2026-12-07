
import unittest
from unittest.mock import Mock, patch

from automatizacion.conectores.supabase import obtener_deportistas


class TestPaginacionSupabase(unittest.TestCase):

    @patch("automatizacion.conectores.supabase.obtener_configuracion")
    @patch("automatizacion.conectores.supabase.requests.get")
    def test_dos_paginas(
        self,
        peticion,
        configuracion,
    ):
        configuracion.return_value = (
            "https://ejemplo.supabase.co",
            "clave_prueba",
        )

        primera_pagina = [
            {"id": i}
            for i in range(1, 1001)
        ]

        segunda_pagina = [
            {"id": i}
            for i in range(1001, 1101)
        ]

        respuesta1 = Mock()
        respuesta1.json.return_value = primera_pagina

        respuesta2 = Mock()
        respuesta2.json.return_value = segunda_pagina

        peticion.side_effect = [
            respuesta1,
            respuesta2,
        ]

        resultado = obtener_deportistas(
            universidad="Wagner"
        )

        self.assertEqual(len(resultado), 1100)
        self.assertEqual(resultado[0]["id"], 1)
        self.assertEqual(resultado[-1]["id"], 1100)
        self.assertEqual(peticion.call_count, 2)

    @patch("automatizacion.conectores.supabase.obtener_configuracion")
    @patch("automatizacion.conectores.supabase.requests.get")
    def test_una_pagina(
        self,
        peticion,
        configuracion,
    ):
        configuracion.return_value = (
            "https://ejemplo.supabase.co",
            "clave_prueba",
        )

        respuesta = Mock()
        respuesta.json.return_value = [
            {"id": 1},
            {"id": 2},
        ]

        peticion.return_value = respuesta

        resultado = obtener_deportistas(
            deporte="atletismo"
        )

        self.assertEqual(len(resultado), 2)
        self.assertEqual(peticion.call_count, 1)

    @patch("automatizacion.conectores.supabase.obtener_configuracion")
    @patch("automatizacion.conectores.supabase.requests.get")
    def test_resultado_vacio(
        self,
        peticion,
        configuracion,
    ):
        configuracion.return_value = (
            "https://ejemplo.supabase.co",
            "clave_prueba",
        )

        respuesta = Mock()
        respuesta.json.return_value = []

        peticion.return_value = respuesta

        resultado = obtener_deportistas(
            universidad="Wagner"
        )

        self.assertEqual(resultado, [])

    def test_exigir_filtro(self):
        with self.assertRaises(ValueError):
            obtener_deportistas()


if __name__ == "__main__":
    unittest.main(verbosity=2)
