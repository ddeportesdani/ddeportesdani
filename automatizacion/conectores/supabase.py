
"""
Conexión general con Supabase para fuentes y estadísticas deportivas.

Incluye consultas paginadas y operaciones de escritura
incrementales sin sobrescribir resultados históricos.
"""

import os
import requests


TIMEOUT = 20
LIMITE_PAGINACION = 500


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


def consultar_paginado(
    tabla,
    columnas,
    filtros=None,
    orden=None,
):
    """Consulta registros mediante paginación."""

    url, clave = obtener_configuracion()

    parametros = {
        "select": columnas,
    }

    if orden:
        parametros["order"] = orden

    if filtros:
        parametros.update(filtros)

    resultados = []
    inicio = 0

    while True:
        cabeceras = crear_cabeceras(clave)
        cabeceras["Range-Unit"] = "items"
        cabeceras["Range"] = (
            f"{inicio}-{inicio + LIMITE_PAGINACION - 1}"
        )

        respuesta = requests.get(
            f"{url}/rest/v1/{tabla}",
            headers=cabeceras,
            params=parametros,
            timeout=TIMEOUT,
        )

        respuesta.raise_for_status()
        datos = respuesta.json()

        if not isinstance(datos, list):
            raise ValueError(
                f"Formato inesperado al consultar {tabla}"
            )

        resultados.extend(datos)

        if len(datos) < LIMITE_PAGINACION:
            break

        inicio += LIMITE_PAGINACION

    return resultados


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


def obtener_registros_inventario():
    """Obtiene universidad y deporte de todos los registros."""

    return consultar_paginado(
        tabla="deportistas",
        columnas="id,universidad,deporte",
        orden="id.asc",
    )


def obtener_deportistas(universidad=None, deporte=None):
    """Consulta deportistas incluyendo su sexo."""

    if not universidad and not deporte:
        raise ValueError("Indica una universidad o un deporte")

    filtros = {}

    if universidad:
        filtros["universidad"] = f"ilike.*{universidad}*"

    if deporte:
        filtros["deporte"] = f"ilike.*{deporte}*"

    return consultar_paginado(
        tabla="deportistas",
        columnas=(
            "id,nombre,apellido,universidad,deporte,"
            "temporada,sexo"
        ),
        filtros=filtros,
        orden="id.asc",
    )


def obtener_deportistas_wagner():
    """Compatibilidad con el conector anterior de Wagner."""
    return obtener_deportistas(universidad="wagner")


def guardar_estadisticas_historial(resultados):
    """
    Inserta resultados nuevos sin modificar los existentes.
    La restricción única deportista_id + fingerprint
    evita duplicados.
    """

    if not isinstance(resultados, list):
        raise ValueError("Los resultados deben estar en una lista")

    if not resultados:
        return []

    url, clave = obtener_configuracion()

    cabeceras = crear_cabeceras(clave)
    cabeceras["Prefer"] = (
        "resolution=ignore-duplicates,return=representation"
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
