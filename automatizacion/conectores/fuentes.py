
"""
Gestión de fuentes de datos de atletismo NCAA.

Esta fase solo define y valida fuentes.
No realiza scraping ni escribe en Supabase.
"""

from urllib.parse import urlparse


TIPOS_FUENTE = {
    "universidad",
    "resultados",
    "calendario",
    "estadisticas",
}


def validar_url(url):
    """Comprueba que la URL sea válida y utilice HTTPS."""

    if not url:
        return False

    try:
        parsed = urlparse(url)
        return (
            parsed.scheme == "https"
            and bool(parsed.netloc)
        )
    except (TypeError, ValueError):
        return False


def normalizar_fuente(datos):
    """Valida y normaliza una fuente deportiva."""

    deporte_clave = str(
        datos.get("deporte_clave") or ""
    ).strip().lower()

    nombre = str(
        datos.get("nombre") or ""
    ).strip()

    tipo = str(
        datos.get("tipo") or ""
    ).strip().lower()

    url_base = str(
        datos.get("url_base") or ""
    ).strip() or None

    deporte_clave = str(datos.get("deporte_clave", "")).strip().lower()

if not deporte_clave:
    raise ValueError("Falta deporte_clave")

if not all(c.isalnum() or c == "_" for c in deporte_clave):
    raise ValueError("deporte_clave contiene caracteres no válidos")

    if not nombre:
        raise ValueError("Falta el nombre de la fuente")

    if tipo not in TIPOS_FUENTE:
        raise ValueError("Tipo de fuente no válido")

    if url_base and not validar_url(url_base):
        raise ValueError("La URL debe ser HTTPS y válida")

    prioridad = int(datos.get("prioridad", 100))

    if prioridad < 1:
        raise ValueError("La prioridad debe ser positiva")

    configuracion = datos.get("configuracion") or {}

    if not isinstance(configuracion, dict):
        raise ValueError("La configuración debe ser un objeto")

    return {
        "deporte_clave": deporte_clave,
        "nombre": nombre,
        "tipo": tipo,
        "url_base": url_base,
        "activa": bool(datos.get("activa", True)),
        "prioridad": prioridad,
        "configuracion": configuracion,
    }

