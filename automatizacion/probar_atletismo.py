
import unittest
from unittest.mock import Mock, patch

from automatizacion.registrar_fuentes import ejecutar

from automatizacion.conectores.atletismo import (
    identificar_modalidad,
    normalizar_resultado,
)

from automatizacion.conectores.fuentes import normalizar_fuente

from automatizacion.conectores.supabase import (
    obtener_fuentes,
    guardar_fuente,
    crear_cabeceras,
)


class TestConectorAtletismo(unittest.TestCase):
    def test_fuente_valida(self):
        fuente = normalizar_fuente({
            "deporte_clave": "atletismo",
            "nombre": "Universidad de prueba",
            "tipo": "universidad",
            "url_base": "https://example.com",
            "prioridad": 1,
        })
    @patch("automatizacion.registrar_fuentes.FUENTES", [{
        "deporte_clave": "atletismo",
        "nombre": "Universidad de prueba",
        "tipo": "universidad",
        "url_base": "https://example.com",
        "prioridad": 1,
    }])
    @patch("automatizacion.registrar_fuentes.guardar_fuente")
    @patch("automatizacion.registrar_fuentes.obtener_fuentes")
    def test_simulacion_no_modifica_supabase(
        self,
        consultar,
        guardar,
    ):
        ejecutar(aplicar=False)

        consultar.assert_not_called()
        guardar.assert_not_called()
    def test_cabeceras_supabase(self):
        cabeceras = crear_cabeceras("clave-prueba")

        self.assertEqual(cabeceras["apikey"], "clave-prueba")
        self.assertEqual(
            cabeceras["Authorization"],
            "Bearer clave-prueba"
        )

    @patch.dict("os.environ", {
        "SUPABASE_URL": "https://ejemplo.supabase.co",
        "SUPABASE_SERVICE_ROLE_KEY": "clave-prueba",
    })
    @patch("automatizacion.conectores.supabase.requests.get")
    def test_consultar_fuentes(self, peticion):
        respuesta = Mock()
        respuesta.json.return_value = []
        peticion.return_value = respuesta

        fuentes = obtener_fuentes()

        self.assertEqual(fuentes, [])
        peticion.assert_called_once()

    @patch.dict("os.environ", {
        "SUPABASE_URL": "https://ejemplo.supabase.co",
        "SUPABASE_SERVICE_ROLE_KEY": "clave-prueba",
    })
    @patch("automatizacion.conectores.supabase.requests.post")
    def test_guardar_fuente(self, peticion):
        respuesta = Mock()
        respuesta.json.return_value = [{
            "id": 1,
            "nombre": "Universidad de prueba",
        }]
        peticion.return_value = respuesta

        fuente = {
            "deporte_clave": "atletismo",
            "nombre": "Universidad de prueba",
            "tipo": "universidad",
            "url_base": "https://example.com",
            "activa": True,
            "prioridad": 1,
            "configuracion": {},
        }

        resultado = guardar_fuente(fuente)

        self.assertEqual(resultado["id"], 1)
        peticion.assert_called_once()

        self.assertEqual(fuente["deporte_clave"], "atletismo")
        self.assertTrue(fuente["activa"])

    def test_rechazar_url_sin_https(self):
        with self.assertRaises(ValueError):
            normalizar_fuente({
                "deporte_clave": "atletismo",
                "nombre": "Fuente de prueba",
                "tipo": "universidad",
                "url_base": "http://example.com",
            })

    def test_aceptar_otro_deporte(self):
    fuente = {
        "deporte_clave": "baloncesto",
        "nombre": "Universidad de prueba",
        "tipo": "universidad",
        "url_base": "https://example.com",
        "activa": False,
        "prioridad": 1,
        "configuracion": {},
    }

    resultado = normalizar_fuente(fuente)

    self.assertEqual(resultado["deporte_clave"], "baloncesto")
    def test_modalidades(self):
        self.assertEqual(
            identificar_modalidad("Indoor Track"),
            "indoor"
        )
        self.assertEqual(
            identificar_modalidad("Outdoor Track"),
            "outdoor"
        )
        self.assertEqual(
            identificar_modalidad("Cross Country"),
            "cross_country"
        )

    def test_resultado_valido(self):
        datos = {
            "modalidad": "indoor",
            "temporada": "2026-2027",
            "fecha": "2026-12-05",
            "competicion": "NCAA Season Opener",
            "prueba": "Mile",
            "marca": "4:12.50",
            "puesto": 3,
            "fuente": "Universidad",
            "url_fuente": "https://example.com/resultado"
        }

        resultado = normalizar_resultado(datos)

        self.assertEqual(
            resultado["deporte_clave"],
            "atletismo"
        )
        self.assertEqual(resultado["modalidad"], "indoor")
        self.assertTrue(resultado["fingerprint"])

    def test_mismo_resultado_mismo_fingerprint(self):
        datos = {
            "modalidad": "cross_country",
            "temporada": "2026-2027",
            "prueba": "8K",
            "marca": "25:30.00",
            "fuente": "Universidad"
        }

        primero = normalizar_resultado(datos)
        segundo = normalizar_resultado(datos)

        self.assertEqual(
            primero["fingerprint"],
            segundo["fingerprint"]
        )

        def test_aceptar_otro_deporte(self):
        fuente = {
            "deporte_clave": "baloncesto",
            "nombre": "Universidad de prueba",
            "tipo": "universidad",
            "url_base": "https://example.com",
            "activa": False,
            "prioridad": 1,
            "configuracion": {},
        }

        resultado = normalizar_fuente(fuente)

        self.assertEqual(resultado["deporte_clave"], "baloncesto")
        }

        with self.assertRaises(ValueError):
            normalizar_resultado(datos)

    def test_modalidades_distintas_fingerprint_distinto(self):
        base = {
            "temporada": "2026-2027",
            "fecha": "2026-12-05",
            "competicion": "Test Meet",
            "prueba": "Mile",
            "marca": "4:12.50",
            "puesto": 3,
            "fuente": "Universidad",
        }

        indoor = normalizar_resultado({
            **base,
            "modalidad": "indoor",
        })

        outdoor = normalizar_resultado({
            **base,
            "modalidad": "outdoor",
        })

        self.assertNotEqual(
            indoor["fingerprint"],
            outdoor["fingerprint"]
        )
if __name__ == "__main__":
    unittest.main(verbosity=2)
