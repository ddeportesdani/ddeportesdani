
"""
Inspección de estadísticas individuales de ESPN.

Lee los boxscores masculino y femenino descargados previamente.
Identifica los campos estadísticos y los datos de cada jugador.

No escribe en Supabase.
"""

import json
from pathlib import Path


DIRECTORIO = Path(__file__).resolve().parent

ARCHIVOS = {
    "masculino": DIRECTORIO / "espn_boxscore_masculino.json",
    "femenino": DIRECTORIO / "espn_boxscore_femenino.json",
}

ARCHIVO_SALIDA = DIRECTORIO / "espn_inspeccion_estadisticas_individuales.json"


def cargar_json(ruta):
    if not ruta.exists():
        raise FileNotFoundError(f"No existe el archivo: {ruta}")

    with ruta.open("r", encoding="utf-8") as archivo:
        return json.load(archivo)


def obtener_nombre_equipo(team):
    if not isinstance(team, dict):
        return None

    return (
        team.get("displayName")
        or team.get("name")
        or team.get("abbreviation")
    )


def inspeccionar_partido(sexo, ruta):
    datos = cargar_json(ruta)

    boxscore = datos.get("boxscore", {})
    equipos = boxscore.get("players", [])

    resultado = {
        "sexo": sexo,
        "archivo": ruta.name,
        "numero_equipos": len(equipos),
        "numero_jugadores": 0,
        "jugadores": [],
        "bloques_estadisticos": [],
        "errores": [],
    }

    for equipo in equipos:
        nombre_equipo = obtener_nombre_equipo(equipo.get("team", {}))

        bloques = equipo.get("statistics", [])

        for bloque in bloques:
            if not isinstance(bloque, dict):
                continue

            claves = bloque.get("keys") or []
            etiquetas = bloque.get("labels") or []
            nombres = bloque.get("names") or []
            atletas = bloque.get("athletes") or []

            # Guardamos la estructura de las columnas.
            resultado["bloques_estadisticos"].append({
                "equipo": nombre_equipo,
                "nombre_bloque": bloque.get("name"),
                "nombre_completo": bloque.get("displayName"),
                "claves": claves,
                "etiquetas": etiquetas,
                "nombres": nombres,
                "numero_jugadores": len(atletas),
            })

            for registro in atletas:
                if not isinstance(registro, dict):
                    continue

                atleta = registro.get("athlete") or {}

                if not isinstance(atleta, dict):
                    atleta = {}

                valores = registro.get("stats") or []

                estadisticas = {}

                for indice, valor in enumerate(valores):
                    clave = (
                        claves[indice]
                        if indice < len(claves)
                        else None
                    )

                    etiqueta = (
                        etiquetas[indice]
                        if indice < len(etiquetas)
                        else None
                    )

                    nombre = (
                        nombres[indice]
                        if indice < len(nombres)
                        else None
                    )

                    identificador_campo = (
                        clave or etiqueta or nombre or f"campo_{indice}"
                    )

                    estadisticas[str(identificador_campo)] = {
                        "valor": valor,
                        "etiqueta": etiqueta,
                        "nombre": nombre,
                    }

                jugador = {
                    "id_espn": atleta.get("id"),
                    "nombre": (
                        atleta.get("displayName")
                        or atleta.get("fullName")
                        or atleta.get("shortName")
                    ),
                    "nombre_corto": atleta.get("shortName"),
                    "equipo": nombre_equipo,
                    "titular": registro.get("starter"),
                    "activo": registro.get("active"),
                    "no_participo": registro.get("didNotPlay"),
                    "expulsado": registro.get("ejected"),
                    "estadisticas": estadisticas,
                    "numero_valores_estadisticos": len(valores),
                    "campos_atleta": list(atleta.keys()),
                }

                resultado["jugadores"].append(jugador)

    resultado["numero_jugadores"] = len(resultado["jugadores"])

    return resultado


def crear_informe():
    informe = {
        "plataforma": "ESPN",
        "fuente": "Summary / Box Score",
        "escritura_supabase": False,
        "resultados": [],
        "resumen": {},
    }

    total_jugadores = 0
    total_con_id = 0
    total_con_estadisticas = 0

    for sexo, ruta in ARCHIVOS.items():
        try:
            resultado = inspeccionar_partido(sexo, ruta)
            informe["resultados"].append(resultado)

            total_jugadores += resultado["numero_jugadores"]

            for jugador in resultado["jugadores"]:
                if jugador["id_espn"]:
                    total_con_id += 1

                if jugador["estadisticas"]:
                    total_con_estadisticas += 1

        except Exception as error:
            informe["resultados"].append({
                "sexo": sexo,
                "archivo": ruta.name,
                "error": str(error),
            })

    informe["resumen"] = {
        "total_jugadores": total_jugadores,
        "jugadores_con_id_espn": total_con_id,
        "jugadores_con_estadisticas": total_con_estadisticas,
        "partidos_inspeccionados": len(informe["resultados"]),
    }

    with ARCHIVO_SALIDA.open("w", encoding="utf-8") as archivo:
        json.dump(
            informe,
            archivo,
            ensure_ascii=False,
            indent=2,
        )

    print("========== INSPECCIÓN DE ESTADÍSTICAS ESPN ==========")
    print(f"Jugadores detectados: {total_jugadores}")
    print(f"Jugadores con ID ESPN: {total_con_id}")
    print(f"Jugadores con estadísticas: {total_con_estadisticas}")

    for resultado in informe["resultados"]:
        print(f"\nSexo: {resultado.get('sexo')}")

        if resultado.get("error"):
            print(f"ERROR: {resultado['error']}")
            continue

        print(f"Jugadores: {resultado['numero_jugadores']}")

        for bloque in resultado["bloques_estadisticos"]:
            print(f"Equipo: {bloque['equipo']}")
            print(f"Claves: {bloque['claves']}")
            print(f"Etiquetas: {bloque['etiquetas']}")
            print(f"Nombres: {bloque['nombres']}")

        if resultado["jugadores"]:
            print("\nEjemplo de jugador:")
            print(json.dumps(
                resultado["jugadores"][0],
                ensure_ascii=False,
                indent=2,
            ))

    print(f"\nInforme guardado: {ARCHIVO_SALIDA}")


if __name__ == "__main__":
    crear_informe()
