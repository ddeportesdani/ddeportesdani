
"""
Prepara el inventario de baloncesto para verificar
el sexo de los deportistas mediante plantillas oficiales.

Solo lectura. No modifica Supabase.
"""

import json
import sys
from pathlib import Path
from collections import defaultdict

DIRECTORIO = Path(__file__).resolve().parent
sys.path.insert(0, str(DIRECTORIO))

from conectores.supabase import obtener_deportistas


def main():
    deportistas = obtener_deportistas(deporte="baloncesto")

    universidades = defaultdict(list)
    nombres_repetidos = defaultdict(list)

    for d in deportistas:
        universidad = (d.get("universidad") or "").strip()

        if not universidad:
            universidad = "UNIVERSIDAD SIN INFORMAR"

        registro = {
            "id": d.get("id"),
            "nombre": d.get("nombre"),
            "apellido": d.get("apellido"),
            "temporada": d.get("temporada"),
            "sexo_actual": d.get("sexo"),
        }

        universidades[universidad].append(registro)

        nombre_completo = (
            f"{d.get('nombre') or ''} "
            f"{d.get('apellido') or ''}"
        ).strip().lower()

        nombres_repetidos[nombre_completo].append({
            "id": d.get("id"),
            "universidad": universidad,
        })

    inventario = []

    for universidad, lista in sorted(universidades.items()):
        inventario.append({
            "universidad": universidad,
            "total_deportistas": len(lista),
            "deportistas": sorted(
                lista,
                key=lambda x: (
                    x.get("apellido") or "",
                    x.get("nombre") or "",
                    x.get("id") or 0,
                ),
            ),
        })

    duplicados = []

    for nombre, registros in nombres_repetidos.items():
        if nombre and len(registros) > 1:
            duplicados.append({
                "nombre": nombre,
                "registros": registros,
            })

    informe = {
        "resumen": {
            "total_deportistas": len(deportistas),
            "total_universidades": len(universidades),
            "grupos_de_universidades": len(inventario),
            "nombres_repetidos": len(duplicados),
            "escritura_supabase": False,
        },
        "universidades": inventario,
        "posibles_duplicados": duplicados,
    }

    ruta = DIRECTORIO / "inventario_plantillas_baloncesto.json"

    with ruta.open("w", encoding="utf-8") as archivo:
        json.dump(
            informe,
            archivo,
            ensure_ascii=False,
            indent=2,
        )

    print("INVENTARIO DE PLANTILLAS")
    print(f"Deportistas: {len(deportistas)}")
    print(f"Universidades: {len(universidades)}")
    print(f"Nombres repetidos: {len(duplicados)}")
    print(f"Archivo generado: {ruta.name}")
    print("Supabase: solo lectura")


if __name__ == "__main__":
    main()
