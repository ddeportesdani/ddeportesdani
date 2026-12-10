
"""
Cruza los deportistas españoles de baloncesto de Supabase
con los jugadores obtenidos de ESPN.

- Utiliza el conector existente de Supabase.
- Compara nombres ignorando tildes y puntuación.
- Comprueba también la universidad/equipo.
- No confirma coincidencias ambiguas.
- No modifica Supabase.
"""

import json
import re
import unicodedata
from pathlib import Path
from difflib import SequenceMatcher

from conectores.supabase import obtener_deportistas


CARPETA = Path(__file__).resolve().parent

ARCHIVO_ESPN = CARPETA / "espn_estadisticas_normalizadas.json"

ARCHIVO_COINCIDENCIAS = CARPETA / "coincidencias_espn.json"
ARCHIVO_CANDIDATOS = CARPETA / "candidatos_espn.json"
ARCHIVO_PENDIENTES = CARPETA / "pendientes_espn.json"

PALABRAS_GENERALES = {
    "university",
    "college",
    "state",
    "of",
    "the",
    "at",
    "univ",
}


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(
        c for c in texto if not unicodedata.combining(c)
    )
    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    return " ".join(texto.split())


def tokens(texto):
    return set(normalizar(texto).split())


def nombre_deportista(deportista):
    return " ".join(
        str(x).strip()
        for x in (
            deportista.get("nombre"),
            deportista.get("apellido"),
        )
        if x
    ).strip()


def puntuacion_nombre(nombre_a, nombre_b):
    a = tokens(nombre_a)
    b = tokens(nombre_b)

    if len(a) < 2 or len(b) < 2:
        return 0.0

    comunes = a & b

    if len(comunes) < 2:
        return 0.0

    cobertura = len(comunes) / min(len(a), len(b))
    proporcion = len(comunes) / max(len(a), len(b))

    similitud = SequenceMatcher(
        None,
        " ".join(sorted(a)),
        " ".join(sorted(b)),
    ).ratio()

    return max(
        cobertura * 0.90 + proporcion * 0.10,
        similitud,
    )


def puntuacion_universidad(universidad, equipo):
    a = tokens(universidad) - PALABRAS_GENERALES
    b = tokens(equipo) - PALABRAS_GENERALES

    if not a or not b:
        return 0.0

    comunes = a & b

    if not comunes:
        return 0.0

    return len(comunes) / min(len(a), len(b))


def guardar_json(archivo, datos):
    with open(archivo, "w", encoding="utf-8") as salida:
        json.dump(
            datos,
            salida,
            ensure_ascii=False,
            indent=2,
        )

    print(f"Archivo generado: {archivo}")


def cargar_jugadores_espn():
    if not ARCHIVO_ESPN.exists():
        raise FileNotFoundError(
            f"No existe el archivo {ARCHIVO_ESPN}"
        )

    with open(ARCHIVO_ESPN, encoding="utf-8") as archivo:
        datos = json.load(archivo)

    jugadores = {}

    for partido in datos.get("partidos", []):
        if partido.get("estado") != "Final":
            continue

        for jugador in partido.get("jugadores", []):
            id_espn = str(jugador.get("id_espn") or "").strip()

            if not id_espn:
                continue

            equipo = jugador.get("equipo") or {}

            registro = {
                "id_espn": id_espn,
                "nombre": jugador.get("nombre"),
                "nombre_corto": jugador.get("nombre_corto"),
                "equipo": equipo.get("nombre"),
                "equipo_id_espn": equipo.get("id_espn"),
                "sexo": partido.get("sexo"),
                "partido_id": partido.get("partido_id"),
                "participo": jugador.get("participo"),
            }

            # Conserva el mismo jugador aunque aparezca
            # en más de un partido.
            jugadores[id_espn] = registro

    return list(jugadores.values())


def crear_registro(deportista, jugador, nombre_score, uni_score):
    return {
        "deportista_id": deportista["id"],
        "nombre_deportista": nombre_deportista(deportista),
        "universidad_supabase": deportista.get("universidad"),
        "division": deportista.get("division"),
        "nombre_espn": jugador.get("nombre"),
        "equipo_espn": jugador.get("equipo"),
        "id_espn": jugador.get("id_espn"),
        "equipo_id_espn": jugador.get("equipo_id_espn"),
        "sexo": jugador.get("sexo"),
        "puntuacion_nombre": round(nombre_score, 3),
        "puntuacion_universidad": round(uni_score, 3),
        "partido_referencia": jugador.get("partido_id"),
        "participo_en_partido": jugador.get("participo"),
    }


def main():
    print("\n========== CRUCE SUPABASE - ESPN ==========")

    print("\n1. Consultando deportistas de baloncesto...")

    deportistas = obtener_deportistas(deporte="baloncesto")

    print(f"Deportistas encontrados: {len(deportistas)}")

    print("\n2. Leyendo jugadores ESPN...")

    jugadores = cargar_jugadores_espn()

    print(f"Jugadores ESPN encontrados: {len(jugadores)}")

    coincidencias = []
    candidatos = []
    pendientes = []

    ids_con_coincidencia = set()

    print("\n3. Comparando nombres y universidades...")

    for deportista in deportistas:
        nombre_db = nombre_deportista(deportista)
        universidad_db = deportista.get("universidad") or ""

        posibles = []

        for jugador in jugadores:
            nombre_score = puntuacion_nombre(
                nombre_db,
                jugador.get("nombre"),
            )

            uni_score = puntuacion_universidad(
                universidad_db,
                jugador.get("equipo"),
            )

            if nombre_score < 0.70 or uni_score < 0.50:
                continue

            registro = crear_registro(
                deportista,
                jugador,
                nombre_score,
                uni_score,
            )

            # Coincidencia automática únicamente cuando
            # nombre y universidad son prácticamente exactos.
            if nombre_score >= 0.95 and uni_score >= 0.99:
                registro["estado"] = "coincidencia_alta"
            else:
                registro["estado"] = "revisar"

            posibles.append(registro)

        posibles.sort(
            key=lambda x: (
                x["puntuacion_nombre"],
                x["puntuacion_universidad"],
            ),
            reverse=True,
        )

        if not posibles:
            pendientes.append({
                "deportista_id": deportista["id"],
                "nombre": nombre_db,
                "universidad": universidad_db,
                "division": deportista.get("division"),
            })
            continue

        mejor = posibles[0]

        # No confirmar si hay dos candidatos prácticamente iguales.
        ambiguo = (
            len(posibles) > 1
            and (
                mejor["puntuacion_nombre"]
                - posibles[1]["puntuacion_nombre"]
            ) < 0.08
            and mejor["id_espn"] != posibles[1]["id_espn"]
        )

        if mejor["estado"] == "coincidencia_alta" and not ambiguo:
            coincidencias.append(mejor)
            ids_con_coincidencia.add(deportista["id"])
        else:
            candidatos.extend(posibles[:5])

    guardar_json(ARCHIVO_COINCIDENCIAS, coincidencias)
    guardar_json(ARCHIVO_CANDIDATOS, candidatos)
    guardar_json(ARCHIVO_PENDIENTES, pendientes)

    print("\n========== RESUMEN ==========")
    print(f"Deportistas Supabase: {len(deportistas)}")
    print(f"Jugadores ESPN: {len(jugadores)}")
    print(f"Coincidencias de alta confianza: {len(coincidencias)}")
    print(f"Candidatos para revisar: {len(candidatos)}")
    print(f"Deportistas pendientes: {len(pendientes)}")

    print("\nESCRITURA EN SUPABASE: DESACTIVADA")
    print("No se ha modificado ningún registro.")


if __name__ == "__main__":
    main()
