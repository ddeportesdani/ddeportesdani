
"""
Normaliza estadísticas individuales de partidos ESPN.

Lee los boxscores masculino y femenino.
Convierte los valores a campos numéricos.
Recupera los metadatos del partido y de los equipos.
No escribe en Supabase.
"""

import json
import re
from pathlib import Path


DIRECTORIO = Path(__file__).resolve().parent

PARTIDOS = {
    "masculino": {
        "archivo": DIRECTORIO / "espn_boxscore_masculino.json",
        "id_esperado": "401921886",
    },
    "femenino": {
        "archivo": DIRECTORIO / "espn_boxscore_femenino.json",
        "id_esperado": "401906086",
    },
}

SALIDA = DIRECTORIO / "espn_estadisticas_normalizadas.json"


def cargar_json(ruta):
    with ruta.open("r", encoding="utf-8") as archivo:
        return json.load(archivo)


def numero(valor):
    """Convierte un valor numérico a int o float."""
    if valor is None:
        return None

    texto = str(valor).strip()

    if not texto or texto in {"--", "-", "N/A"}:
        return None

    try:
        if ":" in texto:
            minutos, segundos = texto.split(":", 1)
            return int(minutos) + int(segundos) / 60

        numero_float = float(texto)

        if numero_float.is_integer():
            return int(numero_float)

        return numero_float

    except (ValueError, TypeError):
        return None


def aciertos_intentos(valor):
    """Convierte '4-9' en (4, 9)."""
    if valor is None:
        return None, None

    coincidencia = re.fullmatch(
        r"\s*(\d+)\s*-\s*(\d+)\s*",
        str(valor)
    )

    if not coincidencia:
        return None, None

    return int(coincidencia.group(1)), int(coincidencia.group(2))


def porcentaje(anotados, intentados):
    if anotados is None or not intentados:
        return None

    return round(anotados / intentados * 100, 2)


def obtener_competicion(datos):
    header = datos.get("header") or {}
    competiciones = header.get("competitions") or []

    if not competiciones:
        return {}

    return competiciones[0]


def obtener_id_equipo(equipo):
    if not isinstance(equipo, dict):
        return None

    identificador = equipo.get("id")

    return str(identificador) if identificador is not None else None


def obtener_datos_competidores(competicion):
    """
    Recupera los datos de localía y marcador desde
    header.competitions[].competitors[].
    """
    resultado = {}

    competidores = competicion.get("competitors") or []

    for competidor in competidores:
        if not isinstance(competidor, dict):
            continue

        equipo = competidor.get("team") or {}

        equipo_id = (
            competidor.get("id")
            or equipo.get("id")
        )

        if equipo_id is None:
            continue

        resultado[str(equipo_id)] = {
            "id_espn": str(equipo_id),
            "nombre": (
                equipo.get("displayName")
                or equipo.get("name")
                or equipo.get("shortDisplayName")
                or equipo.get("abbreviation")
            ),
            "abreviatura": equipo.get("abbreviation"),
            "marcador": competidor.get("score"),
            "local": competidor.get("homeAway"),
            "ganador": competidor.get("winner"),
        }

    return resultado


def obtener_equipo(team, datos_competidores):
    if not isinstance(team, dict):
        team = {}

    equipo_id = obtener_id_equipo(team)
    datos_partido = datos_competidores.get(equipo_id, {})

    return {
        "id_espn": equipo_id or datos_partido.get("id_espn"),
        "nombre": (
            team.get("displayName")
            or team.get("name")
            or team.get("shortDisplayName")
            or datos_partido.get("nombre")
            or team.get("abbreviation")
        ),
        "abreviatura": (
            team.get("abbreviation")
            or datos_partido.get("abreviatura")
        ),
        "marcador": datos_partido.get("marcador"),
        "local": datos_partido.get("local"),
        "ganador": datos_partido.get("ganador"),
    }


def obtener_nombre_partido(competicion, datos_competidores):
    nombre = (
        competicion.get("name")
        or competicion.get("shortName")
    )

    if nombre:
        return nombre

    local = None
    visitante = None

    for equipo in datos_competidores.values():
        if equipo.get("local") == "home":
            local = equipo.get("nombre")
        elif equipo.get("local") == "away":
            visitante = equipo.get("nombre")

    if visitante and local:
        return f"{visitante} vs {local}"

    if local:
        return local

    if visitante:
        return visitante

    return None


def mapear_estadisticas(claves, valores):
    resultado = {}

    for indice, clave in enumerate(claves):
        if indice >= len(valores):
            break

        resultado[clave] = valores[indice]

    return resultado


def normalizar_jugador(registro, claves, equipo):
    atleta = registro.get("athlete") or {}

    if not isinstance(atleta, dict):
        atleta = {}

    valores = registro.get("stats") or []
    originales = mapear_estadisticas(claves, valores)

    fg_anotados, fg_intentados = aciertos_intentos(
        originales.get("fieldGoalsMade-fieldGoalsAttempted")
    )

    triples_anotados, triples_intentados = aciertos_intentos(
        originales.get("threePointFieldGoalsMade-threePointFieldGoalsAttempted")
    )

    libres_anotados, libres_intentados = aciertos_intentos(
        originales.get("freeThrowsMade-freeThrowsAttempted")
    )

    no_participo = registro.get("didNotPlay") is True
    participo = bool(valores) and not no_participo

    estadisticas = None

    if participo:
        estadisticas = {
            "minutos": numero(originales.get("minutes")),
            "puntos": numero(originales.get("points")),

            "tiros_campo_anotados": fg_anotados,
            "tiros_campo_intentados": fg_intentados,
            "porcentaje_tiros_campo": porcentaje(
                fg_anotados, fg_intentados
            ),

            "triples_anotados": triples_anotados,
            "triples_intentados": triples_intentados,
            "porcentaje_triples": porcentaje(
                triples_anotados, triples_intentados
            ),

            "tiros_libres_anotados": libres_anotados,
            "tiros_libres_intentados": libres_intentados,
            "porcentaje_tiros_libres": porcentaje(
                libres_anotados, libres_intentados
            ),

            "rebotes": numero(originales.get("rebounds")),
            "asistencias": numero(originales.get("assists")),
            "perdidas": numero(originales.get("turnovers")),
            "robos": numero(originales.get("steals")),
            "tapones": numero(originales.get("blocks")),
            "rebotes_ofensivos": numero(originales.get("offensiveRebounds")),
            "rebotes_defensivos": numero(originales.get("defensiveRebounds")),
            "faltas": numero(originales.get("fouls")),

            "valores_originales": originales,
        }

    return {
        "id_espn": atleta.get("id"),
        "nombre": (
            atleta.get("displayName")
            or atleta.get("fullName")
            or atleta.get("shortName")
        ),
        "nombre_corto": atleta.get("shortName"),
        "dorsal": atleta.get("jersey"),
        "posicion": (
            atleta.get("position", {}).get("displayName")
            if isinstance(atleta.get("position"), dict)
            else atleta.get("position")
        ),
        "equipo": equipo,
        "titular": registro.get("starter"),
        "participo": participo,
        "no_participo": no_participo,
        "estadisticas": estadisticas,
    }


def normalizar_partido(sexo, configuracion):
    ruta = configuracion["archivo"]
    datos = cargar_json(ruta)

    competicion = obtener_competicion(datos)
    datos_competidores = obtener_datos_competidores(competicion)

    partido_id = (
        competicion.get("id")
        or configuracion["id_esperado"]
    )

    boxscore = datos.get("boxscore") or {}
    bloques_equipos = boxscore.get("players") or []

    equipos = []
    jugadores = []

    for bloque_equipo in bloques_equipos:
        equipo = obtener_equipo(
            bloque_equipo.get("team") or {},
            datos_competidores,
        )

        equipos.append(equipo)

        bloques = bloque_equipo.get("statistics") or []

        for bloque in bloques:
            if not isinstance(bloque, dict):
                continue

            claves = bloque.get("keys") or []
            atletas = bloque.get("athletes") or []

            for registro in atletas:
                jugador = normalizar_jugador(
                    registro,
                    claves,
                    equipo,
                )

                jugadores.append(jugador)

    participantes = [
        jugador for jugador in jugadores
        if jugador["participo"]
    ]

    nombre_partido = obtener_nombre_partido(
        competicion,
        datos_competidores,
    )

    resultado = {
        "sexo": sexo,
        "partido_id": str(partido_id),
        "fecha": competicion.get("date"),
        "nombre_partido": nombre_partido,
        "estado": (
            (competicion.get("status") or {})
            .get("type", {})
            .get("detail")
        ),
        "neutral_site": competicion.get("neutralSite"),
        "equipos": equipos,
        "jugadores": jugadores,
        "resumen": {
            "total_jugadores": len(jugadores),
            "participantes": len(participantes),
            "no_participantes": len(jugadores) - len(participantes),
            "participantes_con_id": sum(
                bool(j["id_espn"]) for j in participantes
            ),
            "participantes_con_puntos": sum(
                j["estadisticas"]["puntos"] is not None
                for j in participantes
            ),
        },
    }

    return resultado


def main():
    informe = {
        "plataforma": "ESPN",
        "tipo_datos": "estadisticas_individuales_por_partido",
        "escritura_supabase": False,
        "partidos": [],
    }

    for sexo, configuracion in PARTIDOS.items():
        try:
            partido = normalizar_partido(sexo, configuracion)
            informe["partidos"].append(partido)

            print(f"\n========== {sexo.upper()} ==========")
            print(f"Partido: {partido['partido_id']}")
            print(f"Nombre: {partido['nombre_partido']}")
            print(f"Fecha: {partido['fecha']}")

            for equipo in partido["equipos"]:
                print(
                    f"Equipo: {equipo['nombre']} | "
                    f"Localía: {equipo['local']} | "
                    f"Marcador: {equipo['marcador']}"
                )

            print(
                f"Jugadores: {partido['resumen']['total_jugadores']}"
            )
            print(
                f"Participantes: {partido['resumen']['participantes']}"
            )
            print(
                f"No participantes: "
                f"{partido['resumen']['no_participantes']}"
            )

        except Exception as error:
            informe["partidos"].append({
                "sexo": sexo,
                "error": str(error),
            })

            print(f"ERROR {sexo}: {error}")

    with SALIDA.open("w", encoding="utf-8") as archivo:
        json.dump(
            informe,
            archivo,
            ensure_ascii=False,
            indent=2,
        )

    partidos_correctos = [
        partido for partido in informe["partidos"]
        if "error" not in partido
    ]

    print("\n========== RESUMEN FINAL ==========")
    print(f"Partidos correctos: {len(partidos_correctos)}")
    print(f"Partidos con error: {len(informe['partidos']) - len(partidos_correctos)}")
    print(f"Informe generado: {SALIDA}")
    print("Escritura en Supabase: NO")


if __name__ == "__main__":
    main()
