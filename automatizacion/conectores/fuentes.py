
from urllib.parse import urlparse


TIPOS_FUENTE = {
    "universidad",
    "resultados",
    "calendario",
    "estadisticas",
}


def validar_url(url):
    if not url:
        return True

    try:
        parsed = urlparse(url)
        return parsed.scheme == "https" and bool(parsed.netloc)
    except Exception:
        return False


def normalizar_fuente(datos):
    if not isinstance(datos, dict):
        raise ValueError("La fuente debe ser un diccionario")

    deporte_clave = str(datos.get("deporte_clave", "")).strip().lower()

    if not deporte_clave:
        raise ValueError("Falta deporte_clave")

    if not all(c.isalnum() or c == "_" for c in deporte_clave):
        raise ValueError("deporte_clave contiene caracteres no válidos")

    nombre = str(datos.get("nombre", "")).strip()
    if not nombre:
        raise ValueError("Falta el nombre de la fuente")

    tipo = str(datos.get("tipo", "")).strip().lower()
    if tipo not in TIPOS_FUENTE:
        raise ValueError(f"Tipo de fuente no válido: {tipo}")

    url_base = datos.get("url_base")
    if url_base:
        url_base = str(url_base).strip()
        if not validar_url(url_base):
            raise ValueError("La URL debe utilizar HTTPS")

    prioridad = datos.get("prioridad", 1)
    if not isinstance(prioridad, int) or prioridad < 1:
        raise ValueError("La prioridad debe ser un entero positivo")

    configuracion = datos.get("configuracion", {})
    if not isinstance(configuracion, dict):
        raise ValueError("La configuración debe ser un diccionario")

    return {
        "deporte_clave": deporte_clave,
        "nombre": nombre,
        "tipo": tipo,
        "url_base": url_base,
        "activa": bool(datos.get("activa", False)),
        "prioridad": prioridad,
        "configuracion": configuracion,
    }
