
"""
Vinculación segura de resultados TFRRS con deportistas NCAA.

Solo acepta coincidencias exactas de nombre normalizado.
No modifica Supabase.
"""

import re
import unicodedata


def normalizar_nombre(nombre):
    """Normaliza un nombre para compararlo sin acentos ni diferencias de formato."""

    if not nombre:
        return ""

    texto = unicodedata.normalize("NFKD", str(nombre))
    texto = "".join(
        caracter
        for caracter in texto
        if not unicodedata.combining(caracter)
    )

    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    texto = re.sub(r"\s+", " ", texto)

    return texto.strip()


def vincular_resultados(resultados, deportistas):
    """Asigna el ID únicamente cuando existe una coincidencia única."""

    indice = {}

    for deportista in deportistas:
        nombre = normalizar_nombre(deportista.get("nombre"))

        if nombre:
            indice.setdefault(nombre, []).append(deportista)

    vinculados = []
    sin_coincidencia = []
    ambiguos = []

    for resultado in resultados:
        datos = dict(resultado)

        nombre = normalizar_nombre(
            datos.get("nombre_deportista")
        )

        coincidencias = indice.get(nombre, [])

        if len(coincidencias) == 1:
            datos["deportista_id"] = coincidencias[0]["deportista_id"]
            vinculados.append(datos)

        elif len(coincidencias) > 1:
            ambiguos.append(datos)

        else:
            sin_coincidencia.append(datos)

    return {
        "vinculados": vinculados,
        "sin_coincidencia": sin_coincidencia,
        "ambiguos": ambiguos,
        "total_vinculados": len(vinculados),
        "total_sin_coincidencia": len(sin_coincidencia),
        "total_ambiguos": len(ambiguos),
    }
