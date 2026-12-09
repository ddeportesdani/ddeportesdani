
"""
Prueba de conexión con Swimcloud para DDeportes Dani.

- Comprueba el acceso a la web pública.
- Comprueba una página pública de resultados.
- Registra códigos HTTP y redirecciones.
- Guarda HTML e informe de diagnóstico.
- No escribe en Supabase.
"""

import json
from pathlib import Path

import requests
from bs4 import BeautifulSoup


DIRECTORIO = Path(__file__).resolve().parent

ARCHIVO_INFORME = DIRECTORIO / "swimcloud_inspeccion.json"

PAGINAS = {
    "inicio": "https://www.swimcloud.com/",
    "resultados": "https://www.swimcloud.com/results/202731/",
}

CABECERAS = {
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


def inspeccionar_pagina(session, nombre, url):
    print(f"\nConsultando {nombre}: {url}")

    resultado = {
        "nombre": nombre,
        "url_solicitada": url,
        "url_final": None,
        "codigo_http": None,
        "content_type": None,
        "longitud": 0,
        "titulo": None,
        "error": None,
        "accesible": False,
    }

    try:
        respuesta = session.get(
            url,
            headers=CABECERAS,
            timeout=30,
        )

        resultado["url_final"] = respuesta.url
        resultado["codigo_http"] = respuesta.status_code
        resultado["content_type"] = respuesta.headers.get(
            "Content-Type"
        )
        resultado["longitud"] = len(respuesta.content)

        if respuesta.status_code == 200:
            soup = BeautifulSoup(
                respuesta.text,
                "html.parser",
            )

            if soup.title:
                resultado["titulo"] = soup.title.get_text(
                    strip=True
                )

            resultado["accesible"] = True

            archivo_html = (
                DIRECTORIO /
                f"swimcloud_{nombre}.html"
            )

            archivo_html.write_text(
                respuesta.text,
                encoding="utf-8",
            )

            resultado["archivo_html"] = str(archivo_html)

            print("  ACCESO CORRECTO")
            print(f"  Título: {resultado['titulo']}")
            print(f"  HTML: {resultado['longitud']} caracteres")

        else:
            resultado["error"] = (
                f"HTTP {respuesta.status_code}"
            )

            print(
                f"  ACCESO NO DISPONIBLE: "
                f"HTTP {respuesta.status_code}"
            )

    except requests.RequestException as error:
        resultado["error"] = str(error)
        print(f"  ERROR DE CONEXIÓN: {error}")

    return resultado


def main():
    print("========== PRUEBA DE SWIMCLOUD ==========")

    session = requests.Session()
    session.headers.update(CABECERAS)

    resultados = []

    for nombre, url in PAGINAS.items():
        resultado = inspeccionar_pagina(
            session,
            nombre,
            url,
        )
        resultados.append(resultado)

    accesibles = sum(
        1 for resultado in resultados
        if resultado["accesible"]
    )

    informe = {
        "plataforma": "Swimcloud",
        "paginas_comprobadas": len(resultados),
        "paginas_accesibles": accesibles,
        "paginas_no_accesibles": (
            len(resultados) - accesibles
        ),
        "resultados": resultados,
        "escritura_supabase": False,
    }

    ARCHIVO_INFORME.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\n========== RESUMEN ==========")
    print(f"PÁGINAS COMPROBADAS: {len(resultados)}")
    print(f"PÁGINAS ACCESIBLES: {accesibles}")
    print(
        "PÁGINAS NO ACCESIBLES: "
        f"{len(resultados) - accesibles}"
    )
    print(f"INFORME: {ARCHIVO_INFORME}")
    print("\nNo se ha escrito nada en Supabase.")


if __name__ == "__main__":
    main()
