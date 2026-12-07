
from conectores.vincular_deportistas_wagner import (
    vincular_deportistas_wagner,
    generar_resumen_vinculacion,
)


def generar_informe(deportistas_detectados):
    resultados = vincular_deportistas_wagner(
        deportistas_detectados
    )

    resumen = generar_resumen_vinculacion(resultados)

    return {
        "resumen": resumen,
        "resultados": resultados,
    }


def mostrar_informe(informe):
    resumen = informe["resumen"]

    print("=" * 45)
    print("INFORME DE DEPORTISTAS WAGNER")
    print("=" * 45)

    print(f"Atletas detectados: {resumen['total']}")
    print(
        f"Coincidencias exactas: "
        f"{resumen['coincidencias_exactas']}"
    )
    print(
        f"Coincidencias ambiguas: "
        f"{resumen['coincidencias_ambiguas']}"
    )
    print(
        f"Sin coincidencia: "
        f"{resumen['sin_coincidencia']}"
    )

    print("-" * 45)

    for resultado in informe["resultados"]:
        print(
            f"{resultado.get('atleta_wagner')} "
            f"| {resultado.get('estado')} "
            f"| ID: {resultado.get('deportista_id', '-')}"
        )

    print("=" * 45)
    print("INFORME FINALIZADO")
