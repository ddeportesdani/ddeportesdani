
import unittest

from automatizacion.conectores.wagner import (
    analizar_plantilla,
    filtrar_espanoles,
    es_deportista_espanol,
)


HTML_PRUEBA = """
<ul>
    <li class="sidearm-roster-player">
        <div class="sidearm-roster-player-name">
            <a href="/sports/mens-track-and-field/roster/eric-marquez">
                Eric Marquez
            </a>
        </div>
        <div class="sidearm-roster-player-hometown">
            Madrid, Spain
        </div>
        <div class="sidearm-roster-player-class">
            Senior
        </div>
        <div class="sidearm-roster-player-image">
            <img src="https://example.com/eric.jpg">
        </div>
    </li>

    <li class="sidearm-roster-player">
        <div class="sidearm-roster-player-name">
            <a href="/sports/mens-track-and-field/roster/john-smith">
                John Smith
            </a>
        </div>
        <div class="sidearm-roster-player-hometown">
            New York, N.Y.
        </div>
        <div class="sidearm-roster-player-class">
            Junior
        </div>
    </li>
</ul>
"""


class PruebasWagner(unittest.TestCase):

    def test_identificar_espana(self):
        self.assertTrue(es_deportista_espanol("Madrid, Spain"))
        self.assertTrue(es_deportista_espanol("España"))
        self.assertFalse(es_deportista_espanol("New York, N.Y."))

    def test_analizar_plantilla(self):
        deportistas = analizar_plantilla(
            HTML_PRUEBA,
            "masculino",
        )

        self.assertEqual(len(deportistas), 2)
        self.assertEqual(deportistas[0]["nombre"], "Eric Marquez")
        self.assertEqual(deportistas[0]["curso"], "Senior")
        self.assertEqual(deportistas[0]["temporada"], "2026-2027")
        self.assertEqual(
            deportistas[0]["foto_url"],
            "https://example.com/eric.jpg",
        )

    def test_filtrar_espanoles(self):
        deportistas = analizar_plantilla(
            HTML_PRUEBA,
            "masculino",
        )

        espanoles = filtrar_espanoles(deportistas)

        self.assertEqual(len(espanoles), 1)
        self.assertEqual(espanoles[0]["nombre"], "Eric Marquez")

    def test_equipo_no_reconocido(self):
        with self.assertRaises(ValueError):
            analizar_plantilla(HTML_PRUEBA, "mixto")

    def test_html_vacio(self):
        with self.assertRaises(ValueError):
            analizar_plantilla("", "masculino")


if __name__ == "__main__":
    unittest.main()
