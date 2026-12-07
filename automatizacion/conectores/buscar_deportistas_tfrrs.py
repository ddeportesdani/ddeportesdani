
"""
Búsqueda de deportistas de atletismo para TFRRS.

Consulta Supabase y prepara los atletas existentes.
No descarga datos ni modifica registros.
"""

from conectores.supabase import obtener_deportistas


def buscar_deportistas_atletismo():
    """Obtiene los deportistas registrados en atletismo."""

    registros = obtener_deportistas(deporte="atletismo")

    deportistas = []

    for registro in registros:
        nombre = registro.get("nombre")
        apellido = registro.get("apellido")

        if not nombre and not apellido:
            continue

        deportistas.append({
            "deportista_id": registro["id"],
            "nombre": " ".join(
                parte for parte in (nombre, apellido) if parte
            ).strip(),
            "universidad": registro.get("universidad"),
            "temporada": registro.get("temporada"),
        })

    return deportistas
