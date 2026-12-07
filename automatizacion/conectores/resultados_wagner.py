
"""
Normalizador de resultados de atletismo de Wagner.

Prepara resultados para su posterior almacenamiento.
No descarga datos ni modifica Supabase.
"""

import hashlib
import json
from datetime import datetime


MODALIDADES = {
    "cross_country": "Campo a través",
    "indoor": "Pista cubierta",
    "outdoor": "Pista al aire libre",
}


def limpiar_texto(valor):
    if valor is None:
        return ""

    return " ".join(str(valor).split()).strip()


def validar_fecha(fecha):
    """Comprueba que la fecha tenga formato YYYY-MM-DD."""

    if not fecha:
        return None

    try:
        datetime.strptime(fecha, "%Y-%m-%d")
        return fecha
    except (ValueError, TypeError):
        raise ValueError("La fecha debe tener formato YYYY-MM-DD")


def generar_fingerprint(resultado):
    """Genera una huella estable para evitar duplicados."""

    campos = [
        resultado["deportista_id"],
        resultado["deporte_clave"],
        resultado["modalidad"],
        resultado["temporada"],
        resultado["fecha"],
        resultado["competicion"],
        resultado["prueba"],
        resultado["marca"],
        resultado["puesto"],
    ]

    contenido = json.dumps(
        campos,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        contenido.encode("utf-8")
    ).hexdigest()


def normalizar_resultado(datos):
    """Valida y normaliza un resultado deportivo."""

    modalidad = limpiar_texto(
        datos.get("modalidad")
    ).lower()

    if modalidad not in MODALIDADES:
        raise ValueError("Modalidad desconocida")

    deportista_id = datos.get("deportista_id")

    if (
        isinstance(deportista_id, bool)
        or not isinstance(deportista_id, int)
        or deportista_id <= 0
    ):
        raise ValueError("ID de deportista no válido")

    temporada = limpiar_texto(datos.get("temporada"))

    if not temporada:
        raise ValueError("Falta la temporada")

    fecha = validar_fecha(datos.get("fecha"))

    competicion = limpiar_texto(
        datos.get("competicion")
    )

    prueba = limpiar_texto(datos.get("prueba"))
    marca = limpiar_texto(datos.get("marca"))

    if not competicion or not prueba or not marca:
        raise ValueError(
            "Faltan datos de competición, prueba o marca"
        )

    puesto = datos.get("puesto")

    if puesto is not None:
        if (
            isinstance(puesto, bool)
            or not isinstance(puesto, int)
            or puesto <= 0
        ):
            raise ValueError("Puesto no válido")

    fuente = limpiar_texto(datos.get("fuente"))
    url_fuente = limpiar_texto(datos.get("url_fuente"))

    if not fuente:
        raise ValueError("Falta la fuente del resultado")

    if not url_fuente.startswith("https://"):
        raise ValueError("La URL de la fuente debe usar HTTPS")

    resultado = {
        "deportista_id": deportista_id,
        "deporte_clave": "atletismo",
        "modalidad": modalidad,
        "temporada": temporada,
        "fecha": fecha,
        "competicion": competicion,
        "prueba": prueba,
        "marca": marca,
        "puesto": puesto,
        "fuente": fuente,
        "url_fuente": url_fuente,
        "datos_extra": {},
    }

    resultado["fingerprint"] = generar_fingerprint(resultado)

    return resultado


def normalizar_lote(resultados):
    """Normaliza una lista y separa los registros rechazados."""

    validos = []
    rechazados = []

    for indice, datos in enumerate(resultados):
        try:
            validos.append(normalizar_resultado(datos))
        except (ValueError, TypeError, KeyError) as error:
            rechazados.append({
                "indice": indice,
                "error": str(error),
            })

    return validos, rechazados
