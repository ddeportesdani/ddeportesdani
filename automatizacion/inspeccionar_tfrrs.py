
"""
Inspección y validación de rosters TFRRS contra Supabase.

- Consulta los 188 deportistas de atletismo.
- Busca equipos en los directorios DI, DII y DIII.
- Compara los nombres con los rosters.
- Reutiliza los rosters descargados mediante una caché.
- Evita duplicar coincidencias.
- No escribe ni modifica datos en Supabase.
"""

import re
import unicodedata
from difflib import SequenceMatcher
from urllib.parse import urljoin

from conectores.supabase import obtener_deportistas
from conectores.tfrrs import descargar_pagina_tfrrs


DIRECTORIOS = {
    "DI": "https://www.tfrrs.org/leagues/49.html",
    "DII": "https://www.tfrrs.org/leagues/50.html",
    "DIII": "https://www.tfrrs.org/leagues/51.html",
}

ALBANY_URL = (
    "https://www.tfrrs.org/teams/"
    "NY_college_f_Albany.html?path=wtrack"
)


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFKD",
        str(texto or ""),
    )

    texto = "".join(
        caracter
        for caracter in texto
        if not unicodedata.combining(caracter)
    )

    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9,\s]", " ", texto)

    return " ".join(texto.split())


def preparar_nombre(nombre):
    texto = normalizar(nombre)

    if "," in texto:
        apellido, nombre_propio = texto.split(",", 1)
        texto = nombre_propio + " " + apellido

    return " ".join(sorted(texto.split()))


def nombre_equivalente(nombre_a, nombre_b):
    a = preparar_nombre(nombre_a)
    b = preparar_nombre(nombre_b)

    if not a or not b:
        return False

    if a == b:
        return True

    return SequenceMatcher(None, a, b).ratio() >= 0.94


def puntuacion(universidad, equipo):
    a = normalizar(universidad)
    b = normalizar(equipo)

    return SequenceMatcher(None, a, b).ratio()


def obtener_equipos():
    equipos = {}

    for division, url in DIRECTORIOS.items():
        print(f"Consultando directorio {division}...")

        pagina = descargar_pagina_tfrrs(url)

        for enlace in pagina["soup"].find_all("a", href=True):
            href = enlace["href"]

            if "/teams/tf/" not in href:
                continue

            nombre = enlace.get_text(" ", strip=True)

            if not nombre:
                continue

            url_equipo = urljoin(url, href)

            equipos[url_equipo] = {
                "nombre": nombre,
                "division": division,
            }

    return equipos


def extraer_roster(url):
    pagina = descargar_pagina_tfrrs(url)
    soup = pagina["soup"]

    atletas = {}

    for enlace in soup.find_all("a", href=True):
        href = enlace["href"]

        if "/athletes/" not in href:
            continue

        nombre = enlace.get_text(" ", strip=True)

        if nombre:
            url_perfil = urljoin(url, href)
            atletas[url_perfil] = nombre

    return atletas


def main():
    print("Consultando deportistas de Supabase...")

    deportistas = obtener_deportistas(
        deporte="atletismo"
    )

    universidades = {}

    for deportista in deportistas:
        universidad = (
            deportista.get("universidad") or ""
        ).strip()

        if not universidad:
            continue

        nombre = " ".join(
            parte
            for parte in (
                deportista.get("nombre"),
                deportista.get("apellido"),
            )
            if parte
        ).strip()

        if not nombre:
            continue

        universidades.setdefault(
            universidad,
            [],
        ).append({
            "id": deportista["id"],
            "nombre": nombre,
        })

    equipos = obtener_equipos()

    # Cada URL se descarga una sola vez.
    rosters_cache = {}
    urls_fallidas = []

    # Una coincidencia por deportista y perfil TFRRS.
    resultados = {}

    for universidad, atletas in sorted(
        universidades.items()
    ):
        candidatos = []

        for url, equipo in equipos.items():
            score = puntuacion(
                universidad,
                equipo["nombre"],
            )

            candidatos.append((
                score,
                url,
                equipo,
            ))

        candidatos.sort(
            key=lambda elemento: elemento[0],
            reverse=True,
        )

        seleccionados = candidatos[:5]

        # Añadimos el roster conocido de Albany.
        if universidad == "Albany Great Danes":
            seleccionados.append((
                1.0,
                ALBANY_URL,
                {
                    "nombre": "Albany",
                    "division": "DI",
                },
            ))

        for _, url, equipo in seleccionados:

            if url not in rosters_cache:
                try:
                    rosters_cache[url] = extraer_roster(url)
                except Exception as error:
                    urls_fallidas.append((
                        url,
                        str(error),
                    ))
                    rosters_cache[url] = None

            roster = rosters_cache[url]

            if not roster:
                continue

            for atleta in atletas:
                for url_perfil, nombre_tfrrs in roster.items():

                    if not nombre_equivalente(
                        atleta["nombre"],
                        nombre_tfrrs,
                    ):
                        continue

                    clave = (
                        atleta["id"],
                        url_perfil,
                    )

                    resultados[clave] = {
                        "universidad": universidad,
                        "deportista_id": atleta["id"],
                        "nombre_supabase": atleta["nombre"],
                        "nombre_tfrrs": nombre_tfrrs,
                        "equipo_tfrrs": equipo["nombre"],
                        "division": equipo["division"],
                        "url_equipo": url,
                        "url_perfil": url_perfil,
                    }

    # Resultados sin duplicar la misma pareja atleta/perfil.
    coincidencias = list(resultados.values())

    ids_encontrados = {
        resultado["deportista_id"]
        for resultado in coincidencias
    }

    # Total de registros de Supabase con coincidencia.
    total_atletas_unicos = len(ids_encontrados)

    # Puede haber más de un perfil/equipo asociado a un atleta.
    coincidencias_repetidas = (
        len(coincidencias) - total_atletas_unicos
    )

    print("\n========== RESULTADO DEL CRUCE ==========")

    print(
        "ATLETAS EN SUPABASE:",
        len(deportistas),
    )

    print(
        "UNIVERSIDADES:",
        len(universidades),
    )

    print(
        "ROSTERS CONSULTADOS:",
        len(rosters_cache),
    )

    print(
        "COINCIDENCIAS TOTALES:",
        len(coincidencias),
    )

    print(
        "ATLETAS CON COINCIDENCIA ÚNICOS:",
        total_atletas_unicos,
    )

    print(
        "COINCIDENCIAS REPETIDAS:",
        coincidencias_repetidas,
    )

    print(
        "ATLETAS SIN COINCIDENCIA:",
        len(deportistas) - total_atletas_unicos,
    )

    print("\n--- COINCIDENCIAS ---")

    for resultado in coincidencias:
        print(
            f"ID {resultado['deportista_id']} | "
            f"{resultado['universidad']} | "
            f"{resultado['nombre_supabase']} = "
            f"{resultado['nombre_tfrrs']}"
        )

        print(
            "EQUIPO:",
            resultado["equipo_tfrrs"],
            resultado["division"],
        )

        print("ROSTER:", resultado["url_equipo"])
        print("PERFIL:", resultado["url_perfil"])

    print("\n--- UNIVERSIDADES SIN COINCIDENCIAS ---")

    universidades_encontradas = {
        resultado["universidad"]
        for resultado in coincidencias
    }

    for universidad in sorted(universidades):
        if universidad not in universidades_encontradas:
            print(universidad)

    print("\n--- ERRORES DE DESCARGA ---")

    print("TOTAL:", len(urls_fallidas))

    for url, error in urls_fallidas:
        print(url, "|", error)


if __name__ == "__main__":
    main()
