

"""
Conexión con Supabase para gestionar fuentes deportivas.

Utiliza las variables de entorno:
- SUPABASE_URL
- SUPABASE_SERVICE_ROLE_KEY

No realiza operaciones al importar el módulo.
"""

import os

import requests


TIMEOUT = 20


def obtener_configuracion():
    """Obtiene y valida las credenciales de Supabase."""

    url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    clave = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()

    if not url:
        raise RuntimeError("Falta la variable SUPABASE_URL")

    if not clave:
        raise RuntimeError(
            "Falta la variable SUPABASE_SERVICE_ROLE_KEY"
        )

    return url, clave


def crear_cabeceras(clave):
    """Construye las cabeceras de autenticación."""

    return {
        "apikey": clave,
        "Authorization": f"Bearer {clave}",
        "Content-Type": "application/json",
    }


def obtener_fuentes(deporte_clave="atletismo"):
    """Consulta las fuentes registradas para un deporte."""

    url, clave = obtener_configuracion()

    endpoint = f"{url}/rest/v1/fuentes_deportivas"

    parametros = {
        "select": (
            "id,deporte_clave,nombre,tipo,url_base,"
            "activa,prioridad,configuracion"
        ),
        "deporte_clave": f"eq.{deporte_clave}",
        "order": "prioridad.asc,nombre.asc",
    }

    respuesta = requests.get(
        endpoint,
        headers=crear_cabeceras(clave),
        params=parametros,
        timeout=TIMEOUT,
    )

    respuesta.raise_for_status()

    datos = respuesta.json()

    if not isinstance(datos, list):
        raise ValueError("Supabase devolvió un formato inesperado")

    return datos


def guardar_fuente(fuente):
    """
    Inserta o actualiza una fuente.

    La combinación deporte_clave + nombre evita duplicados.
    """

    url, clave = obtener_configuracion()

    endpoint = f"{url}/rest/v1/fuentes_deportivas"

    cabeceras = crear_cabeceras(clave)
    cabeceras["Prefer"] = (
        "resolution=merge-duplicates,return=representation"
    )

    parametros = {
        "on_conflict": "deporte_clave,nombre",
    }

    respuesta = requests.post(
        endpoint,
        headers=cabeceras,
        params=parametros,
        json=fuente,
        timeout=TIMEOUT,
    )

    respuesta.raise_for_status()

    datos = respuesta.json()

    if not isinstance(datos, list) or not datos:
        raise ValueError("Supabase no confirmó el registro de la fuente")

    return datos[0]



def obtener_deportistas_wagner():
    """Consulta deportistas de Wagner en Supabase sin modificar datos."""

    url, clave = obtener_configuracion()

    parametros = {
        "select": "id,nombre,apellido,universidad,deporte,temporada",
        "universidad": "ilike.*wagner*",
        "order": "id.asc",
    }

    respuesta = requests.get(
        f"{url}/rest/v1/deportistas",
        headers=crear_cabeceras(clave),
        params=parametros,
        timeout=TIMEOUT,
    )

    respuesta.raise_for_status()

    datos = respuesta.json()

    if not isinstance(datos, list):
        raise ValueError(
            "Supabase devolvió un formato inesperado"
        )

    return datos


    return respuesta.json()
