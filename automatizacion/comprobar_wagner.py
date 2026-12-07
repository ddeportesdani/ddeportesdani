
"""
Comprobador técnico de las fuentes de Wagner.

Solo consulta las cabeceras HTTP mediante HEAD.
No descarga el contenido de las páginas.
No extrae deportistas ni modifica Supabase.
"""

import requests
from urllib.parse import urlparse

from automatizacion.conectores.gestor_fuentes import (
    obtener_fuentes_wagner,
)


TIMEOUT = 15
DOMINIO_AUTORIZADO = "wagnerathletics.com"


def verificar_url(url):
    """Comprueba la respuesta HTTP sin descargar el contenido."""

    if not isinstance(url, str) or not url.startswith("https://"):
        return {
            "estado": "URL no válida",
            "codigo": None,
            "contenido": None,
        }

    dominio = urlparse(url).hostname

    if dominio != DOMINIO_AUTORIZADO:
        return {
            "estado": "Dominio no permitido",
            "codigo": None,
            "contenido": None,
        }

    try:
        respuesta = requests.head(
            url,
            allow_redirects=True,
            timeout=TIMEOUT,
        )

        return {
            "estado": (
                "Accesible"
                if respuesta.ok
                else "Respuesta HTTP no satisfactoria"
            ),
            "codigo": respuesta.status_code,
            "contenido": respuesta.headers.get(
                "Content-Type", "No indicado"
            ),
        }

    except requests.RequestException as error:
        return {
            "estado": f"Error de conexión: {type(error).__name__}",
            "codigo": None,
            "contenido": None,
        }


def comprobar_fuentes():
    """Comprueba las cuatro fuentes registradas, estén activas o no."""

    fuentes = obtener_fuentes_wagner(solo_activas=False)

    if not fuentes:
        print("No se han encontrado fuentes de Wagner.")
        return []

    resultados = []

    print("=" * 50)
    print("COMPROBACIÓN TÉCNICA DE WAGNER")
    print("=" * 50)

    for fuente in fuentes:
        resultado = verificar_url(fuente.get("url_base", ""))

        registro = {
            "nombre": fuente["nombre"],
            "url": fuente.get("url_base", ""),
            **resultado,
        }

        resultados.append(registro)

        print()
        print(registro["nombre"])
        print(f"Estado: {registro['estado']}")
        print(f"Código HTTP: {registro['codigo']}")
        print(f"Contenido: {registro['contenido']}")

    print()
    print("Comprobación finalizada.")
    print("No se han descargado plantillas ni calendarios.")
    print("No se ha modificado Supabase.")

    return resultados


if __name__ == "__main__":
    comprobar_fuentes()
