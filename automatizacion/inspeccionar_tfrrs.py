
"""
Comprueba los rosters TFRRS contra los 188 atletas de Supabase.
Solo lectura: no guarda ni modifica datos.
"""

from difflib import SequenceMatcher
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from conectores.supabase import obtener_deportistas
from conectores.tfrrs import descargar_pagina_tfrrs


DIRECTORIOS = {
    "DI": "https://www.tfrrs.org/leagues/49.html",
    "DII": "https://www.tfrrs.org/leagues/50.html",
    "DIII": "https://www.tfrrs.org/leagues/51.html",
}

# Página de Albany que ya comprobamos que contiene su roster.
ALBANY_URL = (
    "https://www.tfrrs.org/teams/"
    "NY_college_f_Albany.html?path=wtrack"
)


def normalizar(texto):
    import unicodedata
    import re

    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(
        c for c in texto if not unicodedata.combining(c)
    )
    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9,\s]", " ", texto)
    return " ".join(texto.split())


def nombre_equivalente(nombre_a, nombre_b):
    a = normalizar(nombre_a)
    b = normalizar(nombre_b)

    # TFRRS suele presentar "Apellido, Nombre".
    if "," in a:
        partes = a.split(",", 1)
        a = partes[1] + " " + partes[0]

    if "," in b:
        partes = b.split(",", 1)
        b = partes[1] + " " + partes[0]

    palabras_a = sorted(a.split())
    palabras_b = sorted(b.split())

    if palabras_a == palabras_b:
        return True

    # Solo aceptamos similitudes prácticamente exactas.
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

            if "/teams/" not in href:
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
            atletas[urljoin(url, href)] = nombre

    return atletas


def main():
    deportistas = obtener_deportistas(deporte="atletismo")
    equipos = obtener_equipos()

    universidades = {}

    for deportista in deportistas:
        universidad = (
            deportista.get("universidad") or ""
        ).strip()

        if not universidad:
            continue

        universidades.setdefault(universidad, []).append({
            "id": deportista["id"],
            "nombre": " ".join(
                p for p in (
                    deportista.get("nombre"),
                    deportista.get("apellido"),
                ) if p
            ).strip(),
        })

    resultados = []
    rosters_cache = {}
    urls_revisadas = set()
    urls_fallidas = []

    for universidad, atletas in sorted(universidades.items()):
        candidatos = []

        for url, equipo in equipos.items():
            score = puntuacion(
                universidad,
                equipo["nombre"],
            )
            candidatos.append((score, url, equipo))

        candidatos.sort(reverse=True)

        # Revisamos los cinco candidatos más cercanos.
        seleccionados = candidatos[:5]

        # Añadimos la página de Albany ya verificada.
        if universidad == "Albany Great Danes":
            seleccionados.append((
                1.0,
                ALBANY_URL,
                {"nombre": "Albany", "division": "DI"},
            ))

        
        for _, url, equipo in seleccionados:
            if url not in rosters_cache:
                try:
                    rosters_cache[url] = extraer_roster(url)
                    urls_revisadas.add(url)
                except Exception as error:
                    urls_fallidas.append((url, str(error)))
                    continue

            roster = rosters_cache[url]

            for atleta in atletas:
                for url_perfil, nombre_tfrrs in roster.items():
                    if nombre_equivalente(
                        atleta["nombre"],
                        nombre_tfrrs,
                    ):
                        resultados.append({
                            "universidad": universidad,
                            "deportista_id": atleta["id"],
                            "nombre_supabase": atleta["nombre"],
                            "nombre_tfrrs": nombre_tfrrs,
                            "equipo_tfrrs": equipo["nombre"],
                            "division": equipo["division"],
                            "url_equipo": url,
                            "url_perfil": url_perfil,
                        })

                        resultados.append({
                            "universidad": universidad,
                            "deportista_id": atleta["id"],
                            "nombre_supabase": atleta["nombre"],
                            "nombre_tfrrs": nombre_tfrrs,
                            "equipo_tfrrs": equipo["nombre"],
                            "division": equipo["division"],
                            "url_equipo": url,
                            "url_perfil": url_perfil,
                        })

    print("\n========== RESULTADO DEL CRUCE ==========")
    print("ATLETAS EN SUPABASE:", len(deportistas))
    print("UNIVERSIDADES:", len(universidades))
    print("ROSTERS CONSULTADOS:", len(urls_revisadas))
    print("COINCIDENCIAS:", len(resultados))

        ids_encontrados = set(
        r["deportista_id"] for r in resultados
    )

    print(
        "ATLETAS CON COINCIDENCIA ÚNICOS:",
        len(ids_encontrados),
    )

    print(
        "COINCIDENCIAS REPETIDAS:",
        len(resultados) - len(ids_encontrados),
    )

    print(
        "ATLETAS SIN COINCIDENCIA:",
        len(deportistas) - len(ids_encontrados),
    )

    print("\n--- COINCIDENCIAS ---")

    for r in resultados:
        print(
            f"ID {r['deportista_id']} | "
            f"{r['universidad']} | "
            f"{r['nombre_supabase']} = "
            f"{r['nombre_tfrrs']}"
        )
        print("EQUIPO:", r["equipo_tfrrs"], r["division"])
        print("ROSTER:", r["url_equipo"])
        print("PERFIL:", r["url_perfil"])

    print("\n--- UNIVERSIDADES SIN COINCIDENCIAS ---")

    universidades_encontradas = {
        r["universidad"] for r in resultados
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
