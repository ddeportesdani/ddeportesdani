
"""
Descubre equipos TFRRS a partir de los directorios NCAA.
Solo consulta y muestra candidatos. No modifica Supabase.
"""

from difflib import SequenceMatcher
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from conectores.supabase import obtener_deportistas


DIRECTORIOS = {
    "DI": "https://www.tfrrs.org/leagues/49.html",
    "DII": "https://www.tfrrs.org/leagues/50.html",
    "DIII": "https://www.tfrrs.org/leagues/51.html",
}


def normalizar(texto):
    texto = (texto or "").lower()

    reemplazos = {
        "&": " and ",
        ".": " ",
        "'": "",
        "-": " ",
        "(": " ",
        ")": " ",
    }

    for original, nuevo in reemplazos.items():
        texto = texto.replace(original, nuevo)

    return " ".join(texto.split())


def descargar_directorio(url):
    respuesta = requests.get(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept-Language": "en-US,en;q=0.9",
        },
        timeout=30,
    )
    respuesta.raise_for_status()

    soup = BeautifulSoup(respuesta.text, "html.parser")
    equipos = {}

    for enlace in soup.find_all("a", href=True):
        href = enlace["href"]

        if "/teams/" not in href:
            continue

        nombre = enlace.get_text(" ", strip=True)
        url_equipo = urljoin(url, href)

        if not nombre:
            continue

        equipos[url_equipo] = nombre

    return equipos


def puntuacion(universidad, equipo):
    a = normalizar(universidad)
    b = normalizar(equipo)

    secuencia = SequenceMatcher(None, a, b).ratio()

    palabras_a = set(a.split())
    palabras_b = set(b.split())

    if not palabras_a or not palabras_b:
        return secuencia

    solapamiento = (
        len(palabras_a & palabras_b)
        / len(palabras_a | palabras_b)
    )

    return max(secuencia, solapamiento)


def main():
    deportistas = obtener_deportistas(deporte="atletismo")

    universidades = sorted({
        (d.get("universidad") or "").strip()
        for d in deportistas
        if d.get("universidad")
    })

    print("UNIVERSIDADES EN SUPABASE:", len(universidades))

    todos_los_equipos = {}

    for division, url in DIRECTORIOS.items():
        print(f"\nConsultando directorio {division}...")

        equipos = descargar_directorio(url)

        print("Equipos encontrados:", len(equipos))

        for url_equipo, nombre in equipos.items():
            todos_los_equipos[url_equipo] = {
                "nombre": nombre,
                "division": division,
            }

    print("\n--- CANDIDATOS POR UNIVERSIDAD ---")

    for universidad in universidades:
        candidatos = []

        for url, equipo in todos_los_equipos.items():
            score = puntuacion(
                universidad,
                equipo["nombre"],
            )

            candidatos.append((
                score,
                equipo["division"],
                equipo["nombre"],
                url,
            ))

        candidatos.sort(reverse=True)

        print(f"\n{universidad}")

        for score, division, nombre, url in candidatos[:3]:
            print(
                f"  {division} | {nombre} "
                f"| coincidencia: {score:.2f}"
            )
            print(f"  {url}")


if __name__ == "__main__":
    main()
