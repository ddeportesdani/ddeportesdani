
"""
Prueba de conectividad ESPN para DDeportes Dani.

Comprueba los endpoints públicos de referencia
de baloncesto universitario masculino y femenino.

No extrae datos de deportistas.
No escribe en Supabase.
"""

import json
from datetime import datetime
from pathlib import Path

import requests


DIRECTORIO = Path(__file__).resolve().parent

ARCHIVO_INFORME = DIRECTORIO / "espn_inspeccion.json"

ENDPOINTS = {
    "masculino": (
        "https://site.api.espn.com/apis/site/v2/"
        "sports/basketball/mens-college-basketball/scoreboard"
    ),
    "femenino": (
        "https://site.api.espn.com/apis/site/v2/"
        "sports/basketball/womens-college-basketball/scoreboard"
    ),
}

CABECERAS = {
    "User-Agent": "DDeportesDani-Connectivity-Test/1.0",
    "Accept": "application/json",
}


def consultar_endpoint(session, nombre, url):
    print(f"\nConsultando baloncesto {nombre}...")

    resultado = {
        "competicion": nombre,
        "url": url,
        "codigo_http": None,
        "content_type": None,
        "accesible": False,
        "json_valido": False,
        "claves_principales": [],
        "numero_eventos": None,
        "error": None,
    }

    try:
        respuesta = session.get(
            url,
            headers=CABECERAS,
            timeout=25,
        )

        resultado["codigo_http"] = respuesta.status_code
        resultado["content_type"] = respuesta.headers.get(
            "Content-Type"
        )

        if respuesta.status_code != 200:
            resultado["error"] = (
                f"HTTP {respuesta.status_code}"
            )
            print(f"  ERROR: {resultado['error']}")
            return resultado

        resultado["accesible"] = True

        try:
            datos = respuesta.json()
        except ValueError:
            resultado["error"] = "La respuesta no contiene JSON válido"
            print(f"  ERROR: {resultado['error']}")
            return resultado

        if not isinstance(datos, dict):
            resultado["error"] = "Formato JSON inesperado"
            return resultado

        resultado["json_valido"] = True
        resultado["claves_principales"] = list(datos.keys())

        eventos = datos.get("events", [])

        if isinstance(eventos, list):
            resultado["numero_eventos"] = len(eventos)

        print("  CONEXIÓN CORRECTA")
        print(
            "  Eventos en el marcador: "
            f"{resultado['numero_eventos']}"
        )
        print(
            "  Claves JSON: "
            f"{resultado['claves_principales'][:10]}"
        )

    except requests.RequestException as error:
        resultado["error"] = str(error)
        print(f"  ERROR DE CONEXIÓN: {error}")

    return resultado


def main():
    print("========== PRUEBA DE CONEXIÓN ESPN ==========")

    session = requests.Session()

    resultados = []

    for nombre, url in ENDPOINTS.items():
        resultados.append(
            consultar_endpoint(session, nombre, url)
        )

    accesibles = sum(
        1 for resultado in resultados
        if resultado["accesible"]
        and resultado["json_valido"]
    )

    informe = {
        "plataforma": "ESPN",
        "fecha_prueba": datetime.now().isoformat(),
        "endpoints_comprobados": len(resultados),
        "endpoints_accesibles": accesibles,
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
    print(f"ENDPOINTS: {len(resultados)}")
    print(f"ACCESIBLES: {accesibles}")
    print(
        f"NO ACCESIBLES: {len(resultados) - accesibles}"
    )
    print(f"INFORME: {ARCHIVO_INFORME}")
    print("No se ha escrito nada en Supabase.")


if __name__ == "__main__":
    main()
