
"""
Conector de Wagner College.

Analiza HTML de plantillas de atletismo.
No realiza peticiones web ni escribe en Supabase.
"""

from bs4 import BeautifulSoup


TEMPORADA = "2026-2027"

PLANTILLAS = {
    "masculino": {
        "url": (
            "https://wagnerathletics.com/"
            "sports/mens-track-and-field/roster"
        ),
    },
    "femenino": {
        "url": (
            "https://wagnerathletics.com/"
            "sports/womens-track-and-field/roster"
        ),
    },
}


def limpiar_texto(valor):
    """Normaliza espacios y texto."""
    if not valor:
        return ""

    return " ".join(valor.split()).strip()


def es_deportista_espanol(texto):
    """Comprueba si el lugar de procedencia indica España."""
    texto = limpiar_texto(texto).lower()

    referencias = (
        "spain",
        "españa",
        "espana",
    )

    return any(pais in texto for pais in referencias)


def analizar_plantilla(html, equipo):
    """
    Analiza una plantilla y devuelve sus deportistas.

    Recibe HTML como texto. No descarga páginas.
    """

    if equipo not in PLANTILLAS:
        raise ValueError("Equipo no reconocido")

    if not isinstance(html, str) or not html.strip():
        raise ValueError("El HTML está vacío o no es válido")

    soup = BeautifulSoup(html, "html.parser")

    deportistas = []

    tarjetas = soup.select("li.sidearm-roster-player")

    for tarjeta in tarjetas:
        nombre_elemento = tarjeta.select_one(
            ".sidearm-roster-player-name"
        )

        if nombre_elemento is None:
            continue

        nombre = limpiar_texto(nombre_elemento.get_text(" "))

        procedencia_elemento = tarjeta.select_one(
            ".sidearm-roster-player-hometown"
        )

        procedencia = (
            limpiar_texto(procedencia_elemento.get_text(" "))
            if procedencia_elemento
            else ""
        )

        clase_elemento = tarjeta.select_one(
            ".sidearm-roster-player-class"
        )

        curso = (
            limpiar_texto(clase_elemento.get_text(" "))
            if clase_elemento
            else ""
        )

        enlace = nombre_elemento.find("a")

        url_perfil = (
            enlace.get("href", "").strip()
            if enlace
            else ""
        )

        foto_elemento = tarjeta.select_one(
            ".sidearm-roster-player-image img"
        )

        foto_url = ""

        if foto_elemento:
            foto_url = (
                foto_elemento.get("data-src")
                or foto_elemento.get("src")
                or ""
            ).strip()

        deportistas.append({
            "nombre": nombre,
            "equipo": equipo,
            "procedencia": procedencia,
            "curso": curso,
            "temporada": TEMPORADA,
            "url_perfil": url_perfil,
            "foto_url": foto_url,
            "espanol": es_deportista_espanol(procedencia),
            "fuente": PLANTILLAS[equipo]["url"],
        })

    return deportistas


def filtrar_espanoles(deportistas):
    """Devuelve únicamente los deportistas españoles."""

    return [
        deportista
        for deportista in deportistas
        if deportista["espanol"]
    ]
