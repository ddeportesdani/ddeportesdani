
"""
Conexión general con Supabase para fuentes y estadísticas deportivas.
"""

import os
import requests


TIMEOUT = 20


def obtener_configuracion():
    url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    clave = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()

    if not url:
        raise RuntimeError("Falta la variable SUPABASE_URL")

    if not clave:
        raise RuntimeError("Falta SUPABASE_SERVICE_ROLE_KEY")

    return url, clave


def crear_cabeceras(clave):
    return {
        "apikey": clave,
        "Authorization": f"Bearer {clave}",
        "Content-Type": "application/json",
    }


def obtener_fuentes(deporte_clave="atletismo"):
    url, clave = obtener_configuracion()

    respuesta = requests.get(
        f"{url}/rest/v1/fuentes_deportivas",
        headers=crear_cabeceras(clave),
        params={
            "select": (
                "id,deporte_clave,nombre,tipo,url_base,"
                "activa,prioridad,configuracion"
            ),
            "deporte_clave": f"eq.{deporte_clave}",
            "order": "prioridad.asc,nombre.asc",
        },
        timeout=TIMEOUT,
    )

    respuesta.raise_for_status()
    datos = respuesta.json()

    if not isinstance(datos, list):
        raise ValueError("Formato inesperado de fuentes")

    return datos


def guardar_fuente(fuente):
    url, clave = obtener_configuracion()

    cabeceras = crear_cabeceras(clave)
    cabeceras["Prefer"] = (
        "resolution=merge-duplicates,return=representation"
    )

    respuesta = requests.post(
        f"{url}/rest/v1/fuentes_deportivas",
        headers=cabeceras,
        params={"on_conflict": "deporte_clave,nombre"},
        json=fuente,
        timeout=TIMEOUT,
    )

    respuesta.raise_for_status()
    datos = respuesta.json()

    if not isinstance(datos, list) or not datos:
        raise ValueError("Supabase no confirmó el registro")

    return datos[0]


def obtener_deportistas(universidad=None, deporte=None):
    """Consulta deportistas filtrando por universidad o deporte."""

    if not universidad and not deporte:
        raise ValueError("Indica una universidad o un deporte")

    url, clave = obtener_configuracion()

    parametros = {
        "select": "id,nombre,apellido,universidad,deporte,temporada",
        "order": "id.asc",
        "limit": "1000",
    }

    if universidad:
        parametros["universidad"] = f"ilike.*{universidad}*"

    if deporte:
        parametros["deporte"] = f"ilike.*{deporte}*"

    respuesta = requests.get(
        f"{url}/rest/v1/deportistas",
        headers=crear_cabeceras(clave),
        params=parametros,
        timeout=TIMEOUT,
    )

    respuesta.raise_for_status()
    datos = respuesta.json()

    if not isinstance(datos, list):
        raise ValueError("Formato inesperado de deportistas")

    return datos


def obtener_deportistas_wagner():
    """Compatibilidad con el conector anterior de Wagner."""
    return obtener_deportistas(universidad="wagner")


def guardar_estadisticas_historial(resultados):
    """
    Guarda estadísticas históricas sin duplicar fingerprints.
    No modifica la tabla principal de deportistas.
    """

    if not isinstance(resultados, list):
        raise ValueError("Los resultados deben estar en una lista")

    if not resultados:
        return []

    url, clave = obtener_configuracion()

    cabeceras = crear_cabeceras(clave)
    cabeceras["Prefer"] = (
        "resolution=merge-duplicates,return=representation"
    )

    respuesta = requests.post(
        f"{url}/rest/v1/estadisticas_historial",
        headers=cabeceras,
        params={
            "on_conflict": "deportista_id,fingerprint",
        },
        json=resultados,
        timeout=TIMEOUT,
    )

    respuesta.raise_for_status()
    datos = respuesta.json()

    if not isinstance(datos, list):
        raise ValueError("Supabase devolvió un formato inesperado")

    return datos
def obtener_deportistas(universidad=None, deporte=None):
    """Consulta todos los deportistas mediante paginación."""

    if not universidad and not deporte:
        raise ValueError("Indica una universidad o un deporte")

    url, clave = obtener_configuracion()
    resultados = []
    limite = 1000
    inicio = 0

    parametros = {
        "select": "id,nombre,apellido,universidad,deporte,temporada",
        "order": "id.asc",
    }

    if universidad:
        parametros["universidad"] = f"ilike.*{universidad}*"

    if deporte:
        parametros["deporte"] = f"ilike.*{deporte}*"

    while True:
        cabeceras = crear_cabeceras(clave)
        cabeceras["Range-Unit"] = "items"
        cabeceras["Range"] = f"{inicio}-{inicio + limite - 1}"

        respuesta = requests.get(
            f"{url}/rest/v1/deportistas",
            headers=cabeceras,
            params=parametros,
            timeout=TIMEOUT,
        )

        respuesta.raise_for_status()
        datos = respuesta.json()

        if not isinstance(datos, list):
            raise ValueError("Formato inesperado de deportistas")

        resultados.extend(datos)

        if len(datos) < limite:
            break

        inicio += limite

    return resultados
