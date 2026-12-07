
"""
Coordinador del conector de Wagner College.

Consulta las fuentes activas y prepara el plan
de análisis de las plantillas.

No descarga páginas ni modifica Supabase.
"""

from automatizacion.conectores.gestor_fuentes import (
    obtener_fuentes_wagner,
    separar_fuentes_por_tipo,
)


def preparar_plan():
    """Prepara las fuentes disponibles para Wagner."""

    fuentes = obtener_fuentes_wagner(solo_activas=True)

    organizadas = separar_fuentes_por_tipo(fuentes)

    plan = {
        "universidad": organizadas["universidad"],
        "calendario": organizadas["calendario"],
        "total_fuentes": len(fuentes),
        "plantillas_disponibles": len(
            organizadas["universidad"]
        ),
        "calendarios_disponibles": len(
            organizadas["calendario"]
        ),
    }

    return plan


def mostrar_informe(plan):
    """Muestra el estado del conector."""

    print("=" * 45)
    print("INFORME DEL CONECTOR WAGNER")
    print("=" * 45)

    print(f"Fuentes activas: {plan['total_fuentes']}")
    print(
        "Plantillas disponibles: "
        f"{plan['plantillas_disponibles']}"
    )
    print(
        "Calendarios disponibles: "
        f"{plan['calendarios_disponibles']}"
    )

    if plan["total_fuentes"] == 0:
        print()
        print("No hay fuentes activas.")
        print("No se realizará ninguna extracción.")
        return

    print()
    print("PLANTILLAS:")

    for fuente in plan["universidad"]:
        print(f"- {fuente['nombre']}: {fuente['url_base']}")

    print()
    print("CALENDARIOS:")

    for fuente in plan["calendario"]:
        print(f"- {fuente['nombre']}: {fuente['url_base']}")

    print()
    print("MODO SEGURO: no se han modificado datos.")


def ejecutar():
    """Ejecuta el coordinador."""

    plan = preparar_plan()
    mostrar_informe(plan)

    return plan


if __name__ == "__main__":
    ejecutar()
