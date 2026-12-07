
"""
Proceso general de preparación de resultados TFRRS.

No descarga páginas ni escribe en Supabase.
"""

from conectores.buscar_deportistas_tfrrs import (
    buscar_deportistas_atletismo,
)
from conectores.vincular_resultados_tfrrs import (
    vincular_resultados,
)
from conectores.tfrrs import preparar_resultados_tfrrs


def procesar_resultados_tfrrs(resultados, url_fuente):
    deportistas = buscar_deportistas_atletismo()

    normalizacion = preparar_resultados_tfrrs(
        resultados,
        url_fuente,
    )

    vinculacion = vincular_resultados(
        normalizacion["validos"],
        deportistas,
    )

    return {
        "total_recibidos": normalizacion["total_recibidos"],
        "total_validos": normalizacion["total_validos"],
        "total_rechazados": normalizacion["total_rechazados"],
        "total_vinculados": vinculacion["total_vinculados"],
        "total_sin_coincidencia": vinculacion["total_sin_coincidencia"],
        "total_ambiguos": vinculacion["total_ambiguos"],
        "resultados_vinculados": vinculacion["vinculados"],
        "errores_normalizacion": normalizacion["errores"],
        "sin_coincidencia": vinculacion["sin_coincidencia"],
        "ambiguos": vinculacion["ambiguos"],
    }
