
"""
Registro controlado de fuentes deportivas en Supabase.

Por defecto funciona en modo simulación.
Para escribir en Supabase hay que ejecutar con --aplicar.
"""

import argparse

from automatizacion.conectores.fuentes import normalizar_fuente
from automatizacion.conectores.supabase import (
    obtener_fuentes,
    guardar_fuente,
)


# Aquí añadiremos fuentes oficiales verificadas.
# No registrar fuentes inventadas ni direcciones sin comprobar.
FUENTES = [
    {
        "deporte_clave": "atletismo",
        "nombre": "Wagner - Plantilla masculina",
        "tipo": "universidad",
        "url_base": "https://wagnerathletics.com/sports/mens-track-and-field/roster",
       "activa": False,
        "prioridad": 1,
        "configuracion": {"temporada": "2026-2027"},
    },
    {
        "deporte_clave": "atletismo",
        "nombre": "Wagner - Plantilla femenina",
        "tipo": "universidad",
        "url_base": "https://wagnerathletics.com/sports/womens-track-and-field/roster",
        "activa": False,
        "prioridad": 1,
        "configuracion": {"temporada": "2026-2027"},
    },
    {
        "deporte_clave": "atletismo",
        "nombre": "Wagner - Calendario masculino",
        "tipo": "calendario",
        "url_base": "https://wagnerathletics.com/sports/mens-track-and-field/schedule/2026-27",
        "activa": False,
        "prioridad": 1,
        "configuracion": {"temporada": "2026-2027"},
    },
    {
        "deporte_clave": "atletismo",
        "nombre": "Wagner - Calendario femenino",
        "tipo": "calendario",
        "url_base": "https://wagnerathletics.com/sports/womens-track-and-field/schedule",
       "activa": False,
        "prioridad": 1,
        "configuracion": {"temporada": "2026-2027"},
    },
]

def preparar_fuentes(fuentes):
    """Valida las fuentes y separa las correctas de los errores."""

    validas = []
    errores = []

    for posicion, datos in enumerate(fuentes):
        try:
            validas.append(normalizar_fuente(datos))
        except (ValueError, TypeError, KeyError) as error:
            errores.append({
                "posicion": posicion,
                "error": str(error),
            })

    return validas, errores


def ejecutar(aplicar=False):
    """Valida, compara y registra fuentes si se solicita."""

    validas, errores = preparar_fuentes(FUENTES)

    print(f"Fuentes recibidas: {len(FUENTES)}")
    print(f"Fuentes válidas: {len(validas)}")
    print(f"Fuentes rechazadas: {len(errores)}")

    for error in errores:
        print(
            f"ERROR en posición {error['posicion']}: "
            f"{error['error']}"
        )

    if not validas:
        print("No hay fuentes verificadas para registrar.")
        return

    if not aplicar:
        print("\nSIMULACIÓN: no se ha modificado Supabase.")

        for fuente in validas:
            print(
                f"- {fuente['nombre']} "
                f"({fuente['tipo']})"
            )

        return

    existentes = obtener_fuentes("atletismo")

    nombres_existentes = {
        fuente["nombre"].strip().casefold()
        for fuente in existentes
    }

    registradas = 0

    for fuente in validas:
        nombre = fuente["nombre"].strip().casefold()

        if nombre in nombres_existentes:
            print(f"Actualizando: {fuente['nombre']}")
        else:
            print(f"Registrando: {fuente['nombre']}")

        guardar_fuente(fuente)
        registradas += 1

    print(f"\nFuentes procesadas correctamente: {registradas}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--aplicar",
        action="store_true",
        help="Permite escribir las fuentes en Supabase",
    )

    argumentos = parser.parse_args()
    ejecutar(aplicar=argumentos.aplicar)

