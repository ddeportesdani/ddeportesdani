
"""
Gestor de fuentes de Wagner College.

Consulta las fuentes registradas en Supabase
y permite seleccionar las que están activas.

No descarga páginas ni modifica datos deportivos.
"""

from automatizacion.conectores.supabase import obtener_fuentes


NOMBRE_FUENTE = "Wagner"


def filtrar_fuentes_wagner(fuentes, solo_activas=True):
    """
    Selecciona las fuentes correspondientes a Wagner.
    """

    resultado = []

    for fuente in fuentes:
        nombre = fuente.get("nombre", "")

        if not nombre.startswith(NOMBRE_FUENTE):
            continue

        if solo_activas and not fuente.get("activa", False):
            continue

        resultado.append(fuente)

    return resultado


def obtener_fuentes_wagner(solo_activas=True):
    """
    Consulta Supabase y devuelve las fuentes de Wagner.
    """

    fuentes = obtener_fuentes("atletismo")

    return filtrar_fuentes_wagner(
        fuentes,
        solo_activas=solo_activas,
    )


def separar_fuentes_por_tipo(fuentes):
    """
    Organiza las fuentes por tipo.
    """

    resultado = {
        "universidad": [],
        "calendario": [],
        "resultados": [],
        "estadisticas": [],
    }

    for fuente in fuentes:
        tipo = fuente.get("tipo")

        if tipo in resultado:
            resultado[tipo].append(fuente)

    return resultado
