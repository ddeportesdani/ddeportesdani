
"""
Inventario general de universidades y deportes NCAA.

- Lee registros individuales o agrupados.
- Normaliza mayúsculas y acentos.
- Cuenta deportistas y combinaciones.
- Detecta deportes compuestos.
- No modifica Supabase.
"""

import re
import unicodedata


def normalizar_texto(valor):
    """Normaliza texto sin modificar el dato original."""

    if valor is None:
        return ""

    texto = str(valor).strip().casefold()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(
        caracter
        for caracter in texto
        if not unicodedata.combining(caracter)
    )
    return re.sub(r"\s+", " ", texto)


def es_deporte_compuesto(deporte):
    """Detecta registros que contienen varios deportes."""

    texto = normalizar_texto(deporte)

    separadores = [
        r"\s*\+\s*",
        r"\s*&\s*",
        r"\s+y\s+",
    ]

    return any(
        re.search(separador, texto)
        for separador in separadores
    )


def construir_inventario(registros):
    """
    Construye el inventario a partir de registros individuales
    de Supabase o de registros previamente agrupados.
    """

    if not isinstance(registros, list):
        raise ValueError("Los registros deben estar en una lista")

    universidades = {}
    deportes = {}
    combinados = []
    combinaciones = set()

    for registro in registros:
        universidad_original = str(
            registro.get("universidad") or ""
        ).strip()

        deporte_original = str(
            registro.get("deporte") or ""
        ).strip()

        if not universidad_original or not deporte_original:
            continue

        universidad_clave = normalizar_texto(
            universidad_original
        )
        deporte_clave = normalizar_texto(
            deporte_original
        )

        if not universidad_clave or not deporte_clave:
            continue

        # Un registro individual cuenta como un deportista.
        # Un registro agrupado utiliza su columna deportistas.
        cantidad = registro.get("deportistas", 1)

        try:
            cantidad = int(cantidad)
        except (TypeError, ValueError):
            raise ValueError(
                f"Cantidad de deportistas no válida: {cantidad}"
            )

        if cantidad < 0:
            raise ValueError(
                "La cantidad no puede ser negativa"
            )

        combinaciones.add(
            (universidad_clave, deporte_clave)
        )

        if universidad_clave not in universidades:
            universidades[universidad_clave] = {
                "nombre": universidad_original,
                "deportes": {},
                "total_deportistas": 0,
            }

        if deporte_clave not in deportes:
            deportes[deporte_clave] = {
                "nombre": deporte_original,
                "universidades": set(),
                "total_deportistas": 0,
            }

        universidad_info = universidades[universidad_clave]
        deporte_info = deportes[deporte_clave]

        universidad_info["deportes"][deporte_clave] = (
            universidad_info["deportes"].get(
                deporte_clave, 0
            ) + cantidad
        )

        universidad_info["total_deportistas"] += cantidad

        deporte_info["universidades"].add(
            universidad_clave
        )
        deporte_info["total_deportistas"] += cantidad

        if es_deporte_compuesto(deporte_original):
            combinados.append({
                "universidad": universidad_original,
                "deporte": deporte_original,
                "deportistas": cantidad,
            })

    for deporte_info in deportes.values():
        deporte_info["universidades"] = sorted(
            deporte_info["universidades"]
        )

    return {
        "total_combinaciones": len(combinaciones),
        "total_universidades": len(universidades),
        "total_deportes": len(deportes),
        "total_deportistas": sum(
            universidad["total_deportistas"]
            for universidad in universidades.values()
        ),
        "universidades": universidades,
        "deportes": deportes,
        "combinados": combinados,
    }


def generar_inventario_supabase():
    """Obtiene los registros reales de Supabase y crea el inventario."""

    try:
        from conectores.supabase import obtener_registros_inventario
    except ImportError:
        from automatizacion.conectores.supabase import (
            obtener_registros_inventario,
        )

    registros = obtener_registros_inventario()

    return construir_inventario(registros)


def generar_resumen(inventario):
    """Genera un resumen del inventario."""

    return {
        "total_combinaciones": inventario["total_combinaciones"],
        "total_universidades": inventario["total_universidades"],
        "total_deportes": inventario["total_deportes"],
        "total_deportistas": inventario["total_deportistas"],
        "total_deportes_compuestos": len(
            inventario["combinados"]
        ),
    }
