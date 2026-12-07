
"""
Proceso general de preparación y almacenamiento de resultados TFRRS.

- Normaliza resultados.
- Vincula resultados con deportistas NCAA.
- Permite simular el guardado.
- Solo escribe en estadisticas_historial si se autoriza expresamente.
- Nunca modifica la tabla principal deportistas.
"""

from conectores.buscar_deportistas_tfrrs import (
    buscar_deportistas_atletismo,
)
from conectores.vincular_resultados_tfrrs import (
    vincular_resultados,
)
from conectores.tfrrs import preparar_resultados_tfrrs
from conectores.supabase import guardar_estadisticas_historial


def procesar_resultados_tfrrs(
    resultados,
    url_fuente,
    guardar=False,
):
    deportistas = buscar_deportistas_atletismo()

    normalizacion = preparar_resultados_tfrrs(
        resultados,
        url_fuente,
    )

    vinculacion = vincular_resultados(
        normalizacion["validos"],
        deportistas,
    )

    resultados_vinculados = vinculacion["vinculados"]

    informe = {
        "total_recibidos": normalizacion["total_recibidos"],
        "total_validos": normalizacion["total_validos"],
        "total_rechazados": normalizacion["total_rechazados"],
        "total_vinculados": vinculacion["total_vinculados"],
        "total_sin_coincidencia": vinculacion["total_sin_coincidencia"],
        "total_ambiguos": vinculacion["total_ambiguos"],
        "resultados_vinculados": resultados_vinculados,
        "errores_normalizacion": normalizacion["errores"],
        "sin_coincidencia": vinculacion["sin_coincidencia"],
        "ambiguos": vinculacion["ambiguos"],
        "guardado": False,
        "resultados_guardados": 0,
        "modo": "simulacion",
    }

    if not guardar or not resultados_vinculados:
        return informe

    guardados = guardar_estadisticas_historial(
        resultados_vinculados
    )

    informe["guardado"] = True
    informe["resultados_guardados"] = len(guardados)
    informe["modo"] = "real"

    return informe
