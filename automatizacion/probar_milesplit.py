
"""
Prueba técnica de MileSplit para DDeportes Dani.

- Consulta una competición pública.
- Inspecciona el HTML y los datos JSON incrustados.
- Busca resultados de Naiara García Moreno.
- Guarda la página y un informe de inspección.
- No escribe en Supabase.
"""

import json
import re
from pathlib import Path

import requests
from bs4 import BeautifulSoup


DIRECTORIO = Path(__file__).resolve().parent

URL_COMPETICION = (
    "https://ny.milesplit.com/meets/"
    "797099-youree-spence-garcia-invitational-2027/results"
)

ARCHIVO_HTML = DIRECTORIO / "milesplit_pagina_prueba.html"
ARCHIVO_INFORME = DIRECTORIO / "milesplit_inspeccion.json"

BUSCAR_NOMBRE = "naiara garcia"


def descargar_pagina(url):
    cabeceras = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": (
            "text/html,application/xhtml+xml,"
            "application/xml;q=0.9,*/*;q=0.8"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }

    respuesta = requests.get(
        url,
        headers=cabeceras,
        timeout=30,
    )

    respuesta.raise_for_status()
    respuesta.encoding = respuesta.apparent_encoding

    return respuesta.text


def inspeccionar_html(html):
    soup = BeautifulSoup(html, "html.parser")

    texto = soup.get_text(" ", strip=True)
    texto_normalizado = texto.lower()

    scripts = []
    datos_json = []

    for script in soup.find_all("script"):
        contenido = script.string or script.get_text()

        if contenido:
            contenido = contenido.strip()

            scripts.append({
                "tipo": script.get("type"),
                "src": script.get("src"),
                "longitud": len(contenido),
            })

            if (
                script.get("type") == "application/json"
                or script.get("id") in {
                    "__NEXT_DATA__",
                    "__NUXT_DATA__",
                }
            ):
                try:
                    datos_json.append({
                        "id": script.get("id"),
                        "datos": json.loads(contenido),
                    })
                except (json.JSONDecodeError, ValueError):
                    pass

    enlaces = []

    for enlace in soup.find_all("a", href=True):
        nombre = enlace.get_text(" ", strip=True)

        if nombre:
            enlaces.append({
                "texto": nombre[:150],
                "url": enlace["href"],
            })

    coincidencias = []

    for termino in (
        "Naiara Garcia",
        "Naiara García",
        "Garcia Moreno",
        "Garcia",
    ):
        posicion = texto_normalizado.find(termino.lower())

        if posicion >= 0:
            coincidencias.append({
                "termino": termino,
                "fragmento": texto[
                    max(0, posicion - 250):
                    posicion + 500
                ],
            })

    return {
        "titulo": (
            soup.title.get_text(strip=True)
            if soup.title else None
        ),
        "longitud_html": len(html),
        "longitud_texto": len(texto),
        "contiene_naiara": BUSCAR_NOMBRE in texto_normalizado,
        "coincidencias": coincidencias,
        "numero_scripts": len(scripts),
        "scripts": scripts,
        "datos_json": datos_json,
        "enlaces": enlaces[:150],
        "texto_inicial": texto[:5000],
    }


def main():
    print("========== PRUEBA MILESPLIT ==========")
    print(f"URL: {URL_COMPETICION}")

    try:
        html = descargar_pagina(URL_COMPETICION)

        with open(
            ARCHIVO_HTML,
            "w",
            encoding="utf-8",
        ) as archivo:
            archivo.write(html)

        print(f"HTML descargado: {len(html)} caracteres")

        informe = inspeccionar_html(html)

        with open(
            ARCHIVO_INFORME,
            "w",
            encoding="utf-8",
        ) as archivo:
            json.dump(
                informe,
                archivo,
                ensure_ascii=False,
                indent=2,
            )

        print("\n========== RESULTADO ==========")
        print(f"TÍTULO: {informe['titulo']}")
        print(f"LONGITUD HTML: {informe['longitud_html']}")
        print(f"SCRIPTS: {informe['numero_scripts']}")
        print(
            "NAIARA EN HTML: "
            f"{informe['contiene_naiara']}"
        )
        print(
            "COINCIDENCIAS: "
            f"{len(informe['coincidencias'])}"
        )
        print(
            "DATOS JSON INCRUSTADOS: "
            f"{len(informe['datos_json'])}"
        )

        for coincidencia in informe["coincidencias"]:
            print(
                f"\nCoincidencia: {coincidencia['termino']}"
            )
            print(coincidencia["fragmento"])

        print(f"\nINFORME: {ARCHIVO_INFORME}")
        print(f"HTML: {ARCHIVO_HTML}")
        print("\nPrueba terminada. No se ha escrito en Supabase.")

    except requests.exceptions.HTTPError as error:
        print(f"ERROR HTTP: {error}")
        raise

    except requests.exceptions.RequestException as error:
        print(f"ERROR DE CONEXIÓN: {error}")
        raise


if __name__ == "__main__":
    main()
