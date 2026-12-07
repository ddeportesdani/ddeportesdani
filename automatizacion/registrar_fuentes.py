
"""
Registro general de fuentes deportivas en Supabase.

Por defecto funciona en simulación.
Solo escribe con --aplicar.
"""

import argparse

from automatizacion.conectores.fuentes import normalizar_fuente
from automatizacion.conectores.supabase import (
    obtener_fuentes,
    guardar_fuente,
)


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


def ejecutar(aplicar=False, fuentes=None):
    """Registra fuentes de cualquier deporte, si se autoriza."""

    if fuentes is None:
        fuentes = FUENTES

    validas, errores = preparar_fuentes(fuentes)

    print(f"Fuentes recibidas: {len(fuentes)}")
    print(f"Fuentes válidas: {len(validas)}")
    print(f"Fuentes rechazadas: {len(errores)}")

    for error in errores:
        print(f"ERROR {error['posicion']}: {error['error']}")

    if not validas:
        print("No hay fuentes válidas.")
        return

    if not aplicar:
        print("\nSIMULACIÓN: no se ha modificado Supabase.")
        for fuente in validas:
            print(f"- {fuente['nombre']} ({fuente['deporte_clave']})")
        return

    deportes = {fuente["deporte_clave"] for fuente in validas}
    existentes = {}

    for deporte in deportes:
        existentes[deporte] = {
            fuente["nombre"].strip().casefold()
            for fuente in obtener_fuentes(deporte)
        }

    registradas = 0

    for fuente in validas:
        deporte = fuente["deporte_clave"]
        nombre = fuente["nombre"].strip().casefold()

        accion = (
            "Actualizando"
            if nombre in existentes[deporte]
            else "Registrando"
        )

        print(f"{accion}: {fuente['nombre']}")
        guardar_fuente(fuente)
        registradas += 1

    print(f"Fuentes procesadas correctamente: {registradas}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--aplicar", action="store_true")
    argumentos = parser.parse_args()

    ejecutar(aplicar=argumentos.aplicar)
