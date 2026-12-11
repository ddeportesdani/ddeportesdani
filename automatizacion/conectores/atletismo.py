
"""
Conector de atletismo NCAA.

- Normalización de resultados.
- Conservación de indoor, outdoor y cross country.
- Validación de campos.
- Fingerprints estables.
- Identificación de rondas.
- Sin conexiones externas ni escrituras en Supabase.
"""

import hashlib
import json
import math
import re
from datetime import date


MODALIDADES = {
    "track_and_field": "Atletismo",
    "indoor": "Pista cubierta",
    "outdoor": "Pista al aire libre",
    "cross_country": "Campo a través",
}


def limpiar_texto(valor):
    """Limpia espacios y devuelve texto o None."""

    if valor is None:
        return None

    texto = re.sub(r"\s+", " ", str(valor)).strip()
    return texto or None


def identificar_modalidad(valor=None):
    """
    Devuelve la modalidad general de atletismo.
    Acepta indoor, outdoor y cross country.
    """

    return "track_and_field"


def identificar_tipo_modalidad(valor=None):
    """Identifica la modalidad específica cuando está disponible."""

    texto = limpiar_texto(valor)

    if not texto:
        return None

    normalizado = texto.lower().replace("-", "_").replace(" ", "_")

    equivalencias = {
        "indoor": "indoor",
        "i": "indoor",
        "track_indoor": "indoor",
        "outdoor": "outdoor",
        "o": "outdoor",
        "track_outdoor": "outdoor",
        "cross_country": "cross_country",
        "crosscountry": "cross_country",
        "xc": "cross_country",
        "x_country": "cross_country",
    }

    return equivalencias.get(normalizado)


def generar_fingerprint(resultado):
    """
    Genera una huella estable.

    Mantiene el algoritmo anterior para resultados sin ronda.
    Cuando existe ronda, la incorpora para distinguir preliminares,
    semifinales y finales.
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

    ronda = limpiar_texto(
        (resultado.get("datos_extra") or {}).get("ronda")
    )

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
    """
    Valida y normaliza un resultado individual.

    La modalidad general siempre es track_and_field.
    La modalidad específica se conserva en datos_extra.
    """

    if not isinstance(datos, dict):
        raise ValueError("El resultado debe ser un objeto")

    temporada = limpiar_texto(datos.get("temporada"))
    fuente = limpiar_texto(datos.get("fuente"))
    prueba = limpiar_texto(datos.get("prueba"))
    marca = limpiar_texto(datos.get("marca"))

    if not temporada:
        raise ValueError("Falta la temporada")

    if not fuente:
        raise ValueError("Falta la fuente")

    if not prueba or not marca:
        raise ValueError("Falta la prueba o la marca")

    fecha = limpiar_texto(datos.get("fecha"))

    if fecha:
        try:
            date.fromisoformat(fecha)
        except ValueError as error:
            raise ValueError("La fecha no tiene formato ISO válido") from error

    puesto = datos.get("puesto")

    if puesto is not None:
        if isinstance(puesto, bool):
            raise ValueError("El puesto debe ser un número entero")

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

    # Copia para no modificar el objeto original.
    datos_extra = dict(datos_extra)

    modalidad_original = (
        datos.get("modalidad")
        or datos.get("tipo")
        or datos_extra.get("modalidad")
    )

    tipo_modalidad = identificar_tipo_modalidad(
        modalidad_original
    )

    if tipo_modalidad:
        datos_extra["modalidad_original"] = tipo_modalidad

    ronda = (
        datos_extra.get("ronda")
        or datos.get("ronda")
    )

    if ronda:
        datos_extra["ronda"] = limpiar_texto(ronda).upper()

    resultado = {
        "deporte_clave": "atletismo",
        "nombre_deportista": limpiar_texto(
            datos.get("nombre_deportista")
            or datos.get("nombre")
            or datos.get("atleta")
        ),
        "modalidad": identificar_modalidad(modalidad_original),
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
