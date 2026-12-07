
import unittest

from conectores.wagner import (
    analizar_plantilla,
    filtrar_espanoles,
)


HTML = """
<ul>
  <li class="sidearm-roster-player">
    <div class="sidearm-roster-player-name">
      <a href="/sports/mens-track-and-field/roster/alvaro-garcia">
        Alvaro Garcia
      </a>
    </div>
    <div class="sidearm-roster-player-hometown">Madrid, Spain</div>
    <div class="sidearm-roster-player-class">Junior</div>
    <div class="sidearm-roster-player-image">
      <img src="https://example.com/alvaro.jpg">
    </div>
  </li>
  <li class="sidearm-roster-player">
    <div class="sidearm-roster-player-name">John Smith</div>
    <div class="sidearm-roster-player-hometown">New York</div>
  </li>
</ul>
"""


class TestPlantillasWagner(unittest.TestCase):

    def test_detectar_deportistas(self):
        atletas = analizar_plantilla(HTML, "masculino")
        self.assertEqual(len(atletas), 2)

    def test_detectar_espanol(self):
        atletas = analizar_plantilla(HTML, "masculino")
        espanoles = filtrar_espanoles(atletas)
        self.assertEqual(len(espanoles), 1)
        self.assertEqual(espanoles[0]["nombre"], "Alvaro Garcia")

    def test_extraer_foto(self):
        atletas = analizar_plantilla(HTML, "masculino")
        self.assertEqual(
            atletas[0]["foto_url"],
            "https://example.com/alvaro.jpg",
        )

    def test_extraer_perfil(self):
        atletas = analizar_plantilla(HTML, "masculino")
        self.assertIn(
            "/alvaro-garcia",
            atletas[0]["url_perfil"],
        )

    def test_rechazar_equipo_incorrecto(self):
        with self.assertRaises(ValueError):
            analizar_plantilla(HTML, "mixto")


if __name__ == "__main__":
    unittest.main()
