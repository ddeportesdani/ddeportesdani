
import re
import unicodedata


def normalizar_nombre(nombre):
    """Normaliza nombres para comparar sin diferencias de acentos o formato."""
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


def nombre_completo(deportista):
    nombre = deportista.get("nombre", "")
    apellido = deportista.get("apellido", "")

    return normalizar_nombre(f"{nombre} {apellido}")


def buscar_deportistas_wagner(deportistas_detectados, registros_supabase):
    """
    Compara los atletas detectados en Wagner con los registros existentes.

    No modifica Supabase.
    Solo acepta coincidencias exactas de nombre y universidad.
    """

    resultados = []

    for atleta in deportistas_detectados:
        nombre_wagner = normalizar_nombre(
            atleta.get("nombre", "")
        )

        coincidencias = []

        for registro in registros_supabase:
            universidad = normalizar_nombre(
                registro.get("universidad", "")
            )

            nombre_bd = nombre_completo(registro)

            if (
                nombre_wagner
                and nombre_wagner == nombre_bd
                and "wagner" in universidad
            ):
                coincidencias.append(registro)

        if len(coincidencias) == 1:
            resultados.append({
                "estado": "coincidencia_exacta",
                "atleta_wagner": atleta.get("nombre"),
                "deportista_id": coincidencias[0].get("id"),
                "nombre_bd": nombre_completo(coincidencias[0]),
                "universidad": coincidencias[0].get("universidad"),
                "deporte": coincidencias[0].get("deporte"),
            })

        elif len(coincidencias) > 1:
            resultados.append({
                "estado": "coincidencia_ambigua",
                "atleta_wagner": atleta.get("nombre"),
                "posibles_ids": [
                    registro.get("id")
                    for registro in coincidencias
                ],
            })

        else:
            resultados.append({
                "estado": "sin_coincidencia",
                "atleta_wagner": atleta.get("nombre"),
            })

    return resultados
