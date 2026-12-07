
from conectores.inventario_general import (
    generar_inventario_supabase,
    generar_resumen,
)


def mostrar_informe():
    inventario = generar_inventario_supabase()
    resumen = generar_resumen(inventario)

    print("\n===== INVENTARIO NCAA =====")
    print(f"Universidades: {resumen['total_universidades']}")
    print(f"Deportes: {resumen['total_deportes']}")
    print(f"Combinaciones: {resumen['total_combinaciones']}")
    print(f"Deportistas: {resumen['total_deportistas']}")
    print(
        "Deportes compuestos: "
        f"{resumen['total_deportes_compuestos']}"
    )

    print("\n===== TOP 20 UNIVERSIDADES =====")

    universidades = sorted(
        inventario["universidades"].values(),
        key=lambda x: x["total_deportistas"],
        reverse=True,
    )

    for universidad in universidades[:20]:
        print(
            f"{universidad['nombre']}: "
            f"{universidad['total_deportistas']} deportistas"
        )

    print("\n===== DEPORTISTAS POR DEPORTE =====")

    deportes = sorted(
        inventario["deportes"].values(),
        key=lambda x: x["total_deportistas"],
        reverse=True,
    )

    for deporte in deportes:
        print(
            f"{deporte['nombre']}: "
            f"{deporte['total_deportistas']} deportistas"
        )


if __name__ == "__main__":
    mostrar_informe()
