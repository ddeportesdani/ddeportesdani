
from conectores.wagner import (
    analizar_plantilla,
    filtrar_espanoles,
)
from informe_wagner import generar_resumen_vinculacion
from conectores.buscar_deportistas_wagner import (
    buscar_deportistas_wagner,
)


def analizar_plantillas(html_masculino, html_femenino):
    """Analiza ambas plantillas a partir de HTML proporcionado."""

    masculino = analizar_plantilla(html_masculino, "masculino")
    femenino = analizar_plantilla(html_femenino, "femenino")

    todos = masculino + femenino
    espanoles = filtrar_espanoles(todos)

    return {
        "total_detectados": len(todos),
        "espanoles": espanoles,
        "total_espanoles": len(espanoles),
    }


def generar_informe_completo(
    html_masculino,
    html_femenino,
    registros_supabase,
):
    """Analiza plantillas y compara con registros existentes."""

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


def mostrar_informe(informe):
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

    print("\nDEPORTISTAS ESPAÑOLES:")
    for atleta in analisis["espanoles"]:
        print(
            f"- {atleta['nombre']} | "
            f"{atleta['equipo']} | "
            f"{atleta['procedencia']}"
        )

    print("\nMODO SEGURO: no se han modificado datos.")


if __name__ == "__main__":
    print("Coordinador preparado.")
    print("Pendiente de HTML autorizado de las plantillas.")
