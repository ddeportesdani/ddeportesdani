
from automatizacion.conectores.gestor_fuentes import (
    obtener_fuentes_wagner,
    separar_fuentes_por_tipo,
)
from automatizacion.conectores.wagner import (
    PLANTILLAS,
    analizar_plantilla,
    filtrar_espanoles,
)
from automatizacion.conectores.supabase import (
    obtener_deportistas_wagner,
)
from automatizacion.conectores.descargar_plantillas import (
    descargar_html,
)
from automatizacion.conectores.buscar_deportistas_wagner import (
    buscar_deportistas_wagner,
)
from automatizacion.conectores.vincular_deportistas_wagner import (
    generar_resumen_vinculacion,
)


def preparar_plan():
    fuentes = obtener_fuentes_wagner(solo_activas=True)
    organizadas = separar_fuentes_por_tipo(fuentes)

    return {
        "universidad": organizadas["universidad"],
        "calendario": organizadas["calendario"],
        "total_fuentes": len(fuentes),
        "plantillas_disponibles": len(organizadas["universidad"]),
        "calendarios_disponibles": len(organizadas["calendario"]),
    }


def mostrar_informe(plan):
    print("=" * 45)
    print("INFORME DEL CONECTOR WAGNER")
    print("=" * 45)
    print(f"Fuentes activas: {plan['total_fuentes']}")
    print(f"Plantillas disponibles: {plan['plantillas_disponibles']}")
    print(f"Calendarios disponibles: {plan['calendarios_disponibles']}")

    if plan["total_fuentes"] == 0:
        print("No hay fuentes activas. No se realizará extracción.")
        return

    for fuente in plan["universidad"]:
        print(f"- {fuente['nombre']}: {fuente['url_base']}")

    for fuente in plan["calendario"]:
        print(f"- {fuente['nombre']}: {fuente['url_base']}")

    print("MODO SEGURO: no se han modificado datos.")


def analizar_plantillas(html_masculino, html_femenino):
    masculino = analizar_plantilla(html_masculino, "masculino")
    femenino = analizar_plantilla(html_femenino, "femenino")

    todos = masculino + femenino
    espanoles = filtrar_espanoles(todos)

    return {
        "total_detectados": len(todos),
        "espanoles": espanoles,
        "total_espanoles": len(espanoles),
    }


def descargar_y_analizar_plantillas(autorizado=False):
    """
    Descarga y analiza las dos plantillas oficiales.

    Solo debe utilizarse cuando exista autorización para
    descargar y reutilizar los datos de la fuente.
    """

    if not autorizado:
        raise PermissionError(
            "La descarga está desactivada hasta verificar "
            "la autorización de la fuente."
        )

    url_masculino = PLANTILLAS["masculino"]["url"]
    url_femenino = PLANTILLAS["femenino"]["url"]

    html_masculino = descargar_html(
        url_masculino,
        autorizado=True,
    )

    html_femenino = descargar_html(
        url_femenino,
        autorizado=True,
    )

    return analizar_plantillas(
        html_masculino,
        html_femenino,
    )


def generar_informe_completo(
    html_masculino,
    html_femenino,
    registros_supabase,
):
    analisis = analizar_plantillas(
        html_masculino,
        html_femenino,
    )

    vinculaciones = buscar_deportistas_wagner(
        analisis["espanoles"],
        registros_supabase,
    )

    return {
        "analisis": analisis,
        "vinculaciones": vinculaciones,
        "resumen": generar_resumen_vinculacion(vinculaciones),
    }

def generar_informe_desde_supabase(
    html_masculino,
    html_femenino,
):
    """
    Analiza las plantillas y consulta Supabase.
    Solo lee datos: no realiza modificaciones.
    """

    registros_supabase = obtener_deportistas_wagner()

    return generar_informe_completo(
        html_masculino,
        html_femenino,
        registros_supabase,
    )
def mostrar_informe_completo(informe):
    analisis = informe["analisis"]
    resumen = informe["resumen"]

    print("=" * 45)
    print("INFORME WAGNER ATHLETICS")
    print("=" * 45)
    print(f"Atletas detectados: {analisis['total_detectados']}")
    print(f"Atletas españoles: {analisis['total_espanoles']}")
    print(f"Coincidencias exactas: {resumen['coincidencias_exactas']}")
    print(f"Coincidencias ambiguas: {resumen['coincidencias_ambiguas']}")
    print(f"Sin coincidencia: {resumen['sin_coincidencia']}")

    for atleta in analisis["espanoles"]:
        print(f"- {atleta['nombre']} | {atleta['procedencia']}")

    print("MODO SEGURO: no se han modificado datos.")


def ejecutar():
    plan = preparar_plan()
    mostrar_informe(plan)
    return plan


if __name__ == "__main__":
    ejecutar()
