
from conectores.supabase import obtener_deportistas_wagner
from conectores.buscar_deportistas_wagner import (
    buscar_deportistas_wagner,
)


def vincular_deportistas_wagner(deportistas_detectados):
    """
    Relaciona deportistas detectados en Wagner con perfiles existentes
    en Supabase.

    No crea, modifica ni elimina registros.
    """

    if not isinstance(deportistas_detectados, list):
        raise ValueError(
            "Los deportistas detectados deben estar en una lista"
        )

    if not deportistas_detectados:
        return []

    registros_supabase = obtener_deportistas_wagner()

    resultados = buscar_deportistas_wagner(
        deportistas_detectados,
        registros_supabase,
    )

    return resultados


def generar_resumen_vinculacion(resultados):
    """Genera un resumen de las coincidencias encontradas."""

    resumen = {
        "total": len(resultados),
        "coincidencias_exactas": 0,
        "coincidencias_ambiguas": 0,
        "sin_coincidencia": 0,
    }

    for resultado in resultados:
        estado = resultado.get("estado")

        if estado == "coincidencia_exacta":
            resumen["coincidencias_exactas"] += 1

        elif estado == "coincidencia_ambigua":
            resumen["coincidencias_ambiguas"] += 1

        elif estado == "sin_coincidencia":
            resumen["sin_coincidencia"] += 1

    return resumen
