
"""
Conector de atletismo NCAA.

- Normalización de resultados.
- Validación de campos.
- Modalidad general track_and_field.
- Conservación de indoor, outdoor y cross country.
- Fingerprint diferenciado por ronda cuando exista.
- Compatible con fingerprints históricos sin ronda.
- Sin conexiones externas ni escrituras en Supabase.
"""

import hashlib
import json
import math
import re
from datetime import date


MODALIDADES = {
    "track_and_field": "Atletismo",
}


def identificar_modalidad(valor=None):
    """Devuelve la modalidad general de atletismo."""
    return "track_and_field"


def identificar_tipo_modalidad(valor=None):
    """Identifica la modalidad específica cuando la fuente la facilita."""

    texto = str(valor or "").strip().lower()

    if any(x in texto for x in ("cross country", "cross-country", "xc")):
        return "cross_country"

    if "indoor" in texto:
        return "indoor"

    if "outdoor" in texto:
        return "outdoor"

    return "track_and_field"


def limpiar_texto(valor):
    """Limpia espacios y devuelve texto o None."""

    if valor is None:
        return None

    texto = re.sub(r"\s+", " ", str(valor)).strip()
    return texto or None


def generar_fingerprint(resultado):
    """
    Genera una huella estable.

    Si existe ronda, la incorpora para diferenciar resultados
    de distintas rondas de una misma competición.

    Si no existe ronda, mantiene exactamente el algoritmo antiguo.
    """

    campos = [
        resultado["deporte_clave"],
        resultado["modalidad"],
        resultado["temporada"],
        resultado.get("fecha"),
        resultado.get("competicion"),
        resultado.get("prueba"),
        resultado.get("marca"),
        resultado.get("puesto"),
    ]

    datos_extra = resultado.get("datos_extra") or {}
    ronda = limpiar_texto(datos_extra.get("ronda"))

    if ronda:
        campos.append(ronda.upper())

    contenido = json.dumps(
        campos,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        contenido.encode("utf-8")
    ).hexdigest()


def normalizar_resultado(datos):
    """Valida y normaliza un resultado individual."""

    modalidad = identificar_modalidad(
        datos.get("modalidad") or datos.get("tipo")
    )

    modalidad_original = (
        datos.get("modalidad_original")
        or datos.get("modalidad")
        or datos.get("tipo")
    )

    temporada = limpiar_texto(datos.get("temporada"))
    fuente = limpiar_texto(datos.get("fuente"))
    prueba = limpiar_texto(datos.get("prueba"))
    marca = limpiar_texto(datos.get("marca"))

    if not temporada:
        raise ValueError("Falta la temporada")

    if not fuente:
        raise ValueError("Falta la fuente")

    if not prueba and not marca:
        raise ValueError("El resultado necesita prueba o marca")

    fecha = limpiar_texto(datos.get("fecha"))

    if fecha:
        date.fromisoformat(fecha)

    puesto = datos.get("puesto")

    if puesto is not None:
        puesto = int(puesto)

        if puesto < 1:
            raise ValueError("El puesto debe ser positivo")

    valor_numerico = datos.get("valor_numerico")

    if valor_numerico is not None:
        valor_numerico = float(valor_numerico)

        if not math.isfinite(valor_numerico):
            raise ValueError("El valor numérico no es válido")

    datos_extra = datos.get("datos_extra") or {}

    if not isinstance(datos_extra, dict):
        raise ValueError("datos_extra debe ser un objeto")

    datos_extra = dict(datos_extra)

    tipo_modalidad = identificar_tipo_modalidad(
        modalidad_original
    )

    datos_extra.setdefault(
        "modalidad_original",
        tipo_modalidad,
    )

    ronda = limpiar_texto(
        datos_extra.get("ronda") or datos.get("ronda")
    )

    if ronda:
        datos_extra["ronda"] = ronda.upper()

    resultado = {
        "deporte_clave": "atletismo",
        "nombre_deportista": limpiar_texto(
            datos.get("nombre_deportista")
            or datos.get("nombre")
            or datos.get("atleta")
        ),
        "modalidad": modalidad,
        "temporada": temporada,
        "fecha": fecha,
        "competicion": limpiar_texto(
            datos.get("competicion")
        ),
        "prueba": prueba,
        "marca": marca,
        "valor_numerico": valor_numerico,
        "unidad": limpiar_texto(datos.get("unidad")),
        "puesto": puesto,
        "fuente": fuente,
        "url_fuente": limpiar_texto(datos.get("url_fuente")),
        "datos_extra": datos_extra,
    }

    resultado["fingerprint"] = generar_fingerprint(resultado)

    return resultado


def normalizar_lote(resultados):
    """Procesa un lote y separa los válidos de los rechazados."""

    validos = []
    errores = []

    for posicion, datos in enumerate(resultados):
        try:
            validos.append(normalizar_resultado(datos))
        except (ValueError, TypeError, KeyError) as error:
            errores.append({
                "posicion": posicion,
                "error": str(error),
            })

    return {
        "validos": validos,
        "errores": errores,
        "total_recibidos": len(resultados),
        "total_validos": len(validos),
        "total_rechazados": len(errores),
    }
