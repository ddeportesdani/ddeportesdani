
"""
Conector de atletismo NCAA.

Fase inicial:
- Normalización de resultados.
- Validación de campos.
- Identificación de modalidad.
- Generación de fingerprint.
- Sin conexiones externas ni escrituras en Supabase.
"""

import hashlib
import json
import re
from datetime import date


MODALIDADES = {
    "indoor": "Pista cubierta",
    "outdoor": "Pista al aire libre",
    "cross_country": "Campo a través",
}


def identificar_modalidad(valor):
    """Identifica la modalidad a partir del texto recibido."""

    texto = str(valor or "").lower().strip()
    texto = texto.replace("-", "_").replace(" ", "_")

    if any(x in texto for x in ("cross_country", "xc", "crosscountry")):
        return "cross_country"

    if any(x in texto for x in ("indoor", "pista_cubierta")):
        return "indoor"

    if any(x in texto for x in ("outdoor", "pista_aire_libre")):
        return "outdoor"

    return None


def limpiar_texto(valor):
    """Limpia espacios y devuelve texto o None."""

    if valor is None:
        return None

    texto = re.sub(r"\s+", " ", str(valor)).strip()
    return texto or None



def generar_fingerprint(resultado):
    """
    Genera una huella estable para identificar un resultado.

    La restricción UNIQUE (deportista_id, fingerprint) de Supabase
    impedirá insertar dos veces el mismo resultado.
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

    contenido = json.dumps(
        campos,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    return hashlib.sha256(contenido.encode("utf-8")).hexdigest()

def normalizar_resultado(datos):
    """
    Valida y normaliza un resultado individual.

    No inventa campos ausentes y no realiza escrituras.
    """

    modalidad = identificar_modalidad(
        datos.get("modalidad") or datos.get("tipo")
    )

    if modalidad is None:
        raise ValueError("Modalidad desconocida")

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
        "competicion": limpiar_texto(datos.get("competicion")),
        "prueba": prueba,
        "marca": marca,
        "valor_numerico": valor_numerico,
        "unidad": limpiar_texto(datos.get("unidad")),
        "puesto": puesto,
        "fuente": fuente,
        "url_fuente": limpiar_texto(datos.get("url_fuente")),
        "datos_extra": datos.get("datos_extra") or {},
    }

    if not isinstance(resultado["datos_extra"], dict):
        raise ValueError("datos_extra debe ser un objeto")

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

