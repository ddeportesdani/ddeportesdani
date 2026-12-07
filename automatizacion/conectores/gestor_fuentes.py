
"""
Gestor general de fuentes deportivas.

Permite consultar, filtrar y organizar fuentes
de cualquier universidad y deporte.
"""

from automatizacion.conectores.supabase import obtener_fuentes


def filtrar_fuentes(fuentes, universidad=None, solo_activas=True):
    """Filtra fuentes por universidad y estado."""

    resultado = []

    for fuente in fuentes:
        nombre = fuente.get("nombre", "")

        if universidad:
            if not nombre.lower().startswith(universidad.lower()):
                continue

        if solo_activas and not fuente.get("activa", False):
            continue

        resultado.append(fuente)

    return resultado


def obtener_fuentes_universidad(
    universidad,
    deporte_clave="atletismo",
    solo_activas=True,
):
    """Obtiene fuentes de cualquier universidad."""

    fuentes = obtener_fuentes(deporte_clave)

    return filtrar_fuentes(
        fuentes,
        universidad=universidad,
        solo_activas=solo_activas,
    )


def separar_fuentes_por_tipo(fuentes):
    """Organiza las fuentes por tipo."""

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


# Compatibilidad con el conector anterior de Wagner.

def filtrar_fuentes_wagner(fuentes, solo_activas=True):
    return filtrar_fuentes(
        fuentes,
        universidad="Wagner",
        solo_activas=solo_activas,
    )


def obtener_fuentes_wagner(solo_activas=True):
    return obtener_fuentes_universidad(
        universidad="Wagner",
        deporte_clave="atletismo",
        solo_activas=solo_activas,
    )
