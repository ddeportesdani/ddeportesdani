
"""
Cruza deportistas de baloncesto de Supabase con jugadores de ESPN.

- Solo consulta Supabase: no escribe ni modifica datos.
- Lee los jugadores del JSON normalizado de ESPN.
- Agrupa apariciones repetidas por id_espn.
- Compara nombre y universidad/equipo.
- Genera coincidencias, candidatos y pendientes.
"""

import json
import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path


DIRECTORIO = Path(__file__).resolve().parent
sys.path.insert(0, str(DIRECTORIO))

from conectores.supabase import obtener_deportistas  # noqa: E402


ARCHIVO_ESPN = DIRECTORIO / "espn_estadisticas_normalizadas.json"

ARCHIVO_COINCIDENCIAS = DIRECTORIO / "coincidencias_espn.json"
ARCHIVO_CANDIDATOS = DIRECTORIO / "candidatos_espn.json"
ARCHIVO_PENDIENTES = DIRECTORIO / "pendientes_espn.json"

UMBRAL_CANDIDATO = 0.68
UMBRAL_NOMBRE_ALTO = 0.97
UMBRAL_EQUIPO_ALTO = 0.45
MARGEN_AMBIGUEDAD = 0.08

PALABRAS_UNIVERSIDAD = {
    "university", "universidad", "college", "of", "the",
    "at", "and", "de", "la", "el", "los", "las",
    "state", "university"
}


def normalizar(texto):
    """Minúsculas, sin acentos ni signos de puntuación."""

    if texto is None:
        return ""

    texto = str(texto).strip().lower()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()

    return texto


def tokens_utiles(texto):
    return {
        token
        for token in normalizar(texto).split()
        if token not in PALABRAS_UNIVERSIDAD
    }


def nombre_completo(deportista):
    nombre = deportista.get("nombre") or ""
    apellido = deportista.get("apellido") or ""
    return f"{nombre} {apellido}".strip()


def puntuacion_nombre(nombre_a, nombre_b):
    """Combina similitud textual y coincidencia de palabras."""

    a = normalizar(nombre_a)
    b = normalizar(nombre_b)

    if not a or not b:
        return 0.0

    similitud_textual = SequenceMatcher(None, a, b).ratio()

    tokens_a = set(a.split())
    tokens_b = set(b.split())

    if not tokens_a or not tokens_b:
        similitud_palabras = 0.0
    else:
        comunes = len(tokens_a & tokens_b)
        precision = comunes / len(tokens_a)
        cobertura = comunes / len(tokens_b)

        if precision + cobertura:
            similitud_palabras = (
                2 * precision * cobertura
                / (precision + cobertura)
            )
        else:
            similitud_palabras = 0.0

    return max(similitud_textual, similitud_palabras)


def puntuacion_universidad(universidad, equipo):
    """Compara palabras distintivas de universidad y equipo ESPN."""

    a = tokens_utiles(universidad)
    b = tokens_utiles(equipo)

    if not a or not b:
        return 0.0

    comunes = len(a & b)

    if not comunes:
        return 0.0

    return comunes / min(len(a), len(b))


def cargar_jugadores_espn():
    if not ARCHIVO_ESPN.exists():
        raise FileNotFoundError(
            f"No existe el archivo {ARCHIVO_ESPN}"
        )

    with ARCHIVO_ESPN.open("r", encoding="utf-8") as archivo:
        datos = json.load(archivo)

    partidos = datos.get("partidos", [])

    if not isinstance(partidos, list):
        raise ValueError(
            "El campo 'partidos' del JSON de ESPN no es una lista"
        )

    jugadores = {}

    for partido in partidos:
        if not isinstance(partido, dict):
            continue

        partido_id = partido.get("partido_id")
        sexo = partido.get("sexo")
        estado = partido.get("estado")

        for jugador in partido.get("jugadores", []):
            if not isinstance(jugador, dict):
                continue

            id_espn = jugador.get("id_espn")
            nombre = jugador.get("nombre")

            if not id_espn or not nombre:
                continue

            id_espn = str(id_espn)
            equipo = jugador.get("equipo") or {}

            if not isinstance(equipo, dict):
                equipo = {}

            registro = jugadores.setdefault(
                id_espn,
                {
                    "id_espn": id_espn,
                    "nombre": nombre,
                    "equipos": set(),
                    "partidos": set(),
                    "sexos": set(),
                    "apariciones": 0,
                    "participaciones": 0,
                },
            )

            nombre_equipo = equipo.get("nombre")
            if nombre_equipo:
                registro["equipos"].add(str(nombre_equipo))

            if partido_id is not None:
                registro["partidos"].add(str(partido_id))

            if sexo:
                registro["sexos"].add(str(sexo))

            registro["apariciones"] += 1

            if jugador.get("participo") is True:
                registro["participaciones"] += 1
            elif jugador.get("didNotPlay") is False:
                registro["participaciones"] += 1
            elif jugador.get("estadisticas"):
                registro["participaciones"] += 1

    resultado = []

    for jugador in jugadores.values():
        jugador["equipos"] = sorted(jugador["equipos"])
        jugador["partidos"] = sorted(jugador["partidos"])
        jugador["sexos"] = sorted(jugador["sexos"])
        resultado.append(jugador)

    return resultado


def preparar_deportistas():
    deportistas = obtener_deportistas(deporte="baloncesto")

    resultado = []

    for deportista in deportistas:
        if not deportista.get("id"):
            continue

        resultado.append({
            "id": deportista.get("id"),
            "nombre": deportista.get("nombre"),
            "apellido": deportista.get("apellido"),
            "nombre_completo": nombre_completo(deportista),
            "universidad": deportista.get("universidad"),
            "deporte": deportista.get("deporte"),
            "temporada": deportista.get("temporada"),
        })

    return resultado


def comparar_deportista(deportista, jugadores_espn):
    nombre_db = deportista["nombre_completo"]
    universidad_db = deportista.get("universidad") or ""

    opciones = []

    for jugador in jugadores_espn:
        score_nombre = puntuacion_nombre(
            nombre_db,
            jugador["nombre"],
        )

        if score_nombre < UMBRAL_CANDIDATO:
            continue

        equipos = jugador.get("equipos", [])

        if equipos:
            score_equipo = max(
                puntuacion_universidad(universidad_db, equipo)
                for equipo in equipos
            )
        else:
            score_equipo = 0.0

        puntuacion_total = (
            score_nombre * 0.75
            + score_equipo * 0.25
        )

        opciones.append({
            "id_espn": jugador["id_espn"],
            "nombre_espn": jugador["nombre"],
            "equipos_espn": equipos,
            "partidos_espn": jugador["partidos"],
            "apariciones_espn": jugador["apariciones"],
            "participaciones_espn": jugador["participaciones"],
            "puntuacion_nombre": round(score_nombre, 4),
            "puntuacion_equipo": round(score_equipo, 4),
            "puntuacion_total": round(puntuacion_total, 4),
        })

    opciones.sort(
        key=lambda opcion: (
            opcion["puntuacion_total"],
            opcion["puntuacion_nombre"],
        ),
        reverse=True,
    )

    return opciones


def guardar_json(ruta, contenido):
    with ruta.open("w", encoding="utf-8") as archivo:
        json.dump(
            contenido,
            archivo,
            ensure_ascii=False,
            indent=2,
        )


def main():
    print("========== CRUCE SUPABASE - ESPN ==========")

    jugadores_espn = cargar_jugadores_espn()
    print(f"Jugadores únicos ESPN: {len(jugadores_espn)}")

    deportistas = preparar_deportistas()
    print(f"Deportistas de baloncesto en Supabase: {len(deportistas)}")

    coincidencias = []
    candidatos = []
    pendientes = []

    for indice, deportista in enumerate(deportistas, start=1):
        opciones = comparar_deportista(
            deportista,
            jugadores_espn,
        )

        registro = {
            "deportista_id": deportista["id"],
            "nombre_supabase": deportista["nombre_completo"],
            "universidad_supabase": deportista["universidad"],
            "temporada": deportista["temporada"],
        }

        if not opciones:
            pendientes.append({
                **registro,
                "motivo": (
                    "No se encontró un jugador con suficiente "
                    "similitud de nombre en los partidos analizados."
                ),
            })
            continue

        mejor = opciones[0]
        segundo = opciones[1] if len(opciones) > 1 else None

        margen = (
            mejor["puntuacion_total"]
            - segundo["puntuacion_total"]
            if segundo
            else 1.0
        )

        resultado = {
            **registro,
            "mejor_candidato": mejor,
            "otros_candidatos": opciones[1:5],
            "margen_frente_al_segundo": round(margen, 4),
        }

        alta_confianza = (
            mejor["puntuacion_nombre"] >= UMBRAL_NOMBRE_ALTO
            and mejor["puntuacion_equipo"] >= UMBRAL_EQUIPO_ALTO
            and margen >= MARGEN_AMBIGUEDAD
        )

        if alta_confianza:
            coincidencias.append(resultado)
        else:
            resultado["motivo_revision"] = (
                "Revisar nombre, universidad o posibles homónimos."
            )
            candidatos.append(resultado)

        if indice % 50 == 0:
            print(
                f"Procesados {indice}/{len(deportistas)} deportistas"
            )

    metadatos = {
        "fuente": "ESPN",
        "archivo_entrada": ARCHIVO_ESPN.name,
        "deportistas_supabase": len(deportistas),
        "jugadores_espn_unicos": len(jugadores_espn),
        "coincidencias_alta_confianza": len(coincidencias),
        "candidatos_revision": len(candidatos),
        "pendientes": len(pendientes),
        "escritura_supabase": False,
        "alcance": (
            "Solo se comparan los jugadores incluidos en los partidos "
            "presentes en el JSON normalizado. No representa todavía "
            "un cruce completo contra todas las plantillas NCAA."
        ),
    }

    guardar_json(
        ARCHIVO_COINCIDENCIAS,
        {
            "resumen": metadatos,
            "coincidencias": coincidencias,
        },
    )

    guardar_json(
        ARCHIVO_CANDIDATOS,
        {
            "resumen": metadatos,
            "candidatos": candidatos,
        },
    )

    guardar_json(
        ARCHIVO_PENDIENTES,
        {
            "resumen": metadatos,
            "pendientes": pendientes,
        },
    )

    print("\n========== RESULTADO ==========")
    print(f"Coincidencias de alta confianza: {len(coincidencias)}")
    print(f"Candidatos para revisar: {len(candidatos)}")
    print(f"Pendientes: {len(pendientes)}")
    print("Escritura en Supabase: NO")
    print("Informes JSON generados correctamente.")


if __name__ == "__main__":
    main()
