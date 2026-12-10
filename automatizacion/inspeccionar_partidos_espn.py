
"""
Inspección de partidos ESPN para DDeportes Dani.

- Consulta los marcadores masculinos y femeninos.
- Extrae equipos, fechas, resultados e identificadores.
- Localiza enlaces disponibles a estadísticas y box scores.
- Guarda un informe JSON.
- No escribe en Supabase.
"""

import json
from pathlib import Path

import requests


DIRECTORIO = Path(__file__).resolve().parent
ARCHIVO_SALIDA = DIRECTORIO / "espn_inspeccion_partidos.json"

ENDPOINTS = {
    "masculino": (
        "https://site.api.espn.com/apis/site/v2/"
        "sports/basketball/mens-college-basketball/scoreboard"
    ),
    "femenino": (
        "https://site.api.espn.com/apis/site/v2/"
        "sports/basketball/womens-college-basketball/scoreboard"
    ),
}

CABECERAS = {
    "User-Agent": "DDeportesDani-DataInspection/1.0",
    "Accept": "application/json",
}


def extraer_enlaces(objeto):
    enlaces = []

    if isinstance(objeto, dict):
        if "href" in objeto and isinstance(objeto["href"], str):
            enlaces.append({
                "texto": objeto.get("text"),
                "rel": objeto.get("rel"),
                "href": objeto["href"],
            })

        for valor in objeto.values():
            enlaces.extend(extraer_enlaces(valor))

    elif isinstance(objeto, list):
        for elemento in objeto:
            enlaces.extend(extraer_enlaces(elemento))

    return enlaces


def inspeccionar_evento(evento):
    competiciones = evento.get("competitions") or []
    partidos = []

    for competicion in competiciones:
        equipos = []

        for participante in competicion.get("competitors", []):
            equipo = participante.get("team") or {}

            equipos.append({
                "nombre": equipo.get("displayName"),
                "nombre_corto": equipo.get("shortDisplayName"),
                "abreviatura": equipo.get("abbreviation"),
                "id_equipo": equipo.get("id"),
                "localia": participante.get("homeAway"),
                "resultado": participante.get("score"),
                "ganador": participante.get("winner"),
                "estadisticas_disponibles": bool(
                    participante.get("statistics")
                ),
            })

        partidos.append({
            "equipos": equipos,
            "estado": (competicion.get("status") or {}).get(
                "type", {}
            ).get("description"),
            "enlaces": extraer_enlaces(competicion.get("links", [])),
        })

    return {
        "id_partido": evento.get("id"),
        "fecha": evento.get("date"),
        "nombre": evento.get("name"),
        "nombre_corto": evento.get("shortName"),
        "estado": (evento.get("status") or {}).get(
            "type", {}
        ).get("description"),
        "partidos": partidos,
        "enlaces": extraer_enlaces(evento.get("links", [])),
    }


def consultar_competicion(session, nombre, url):
    print(f"\n========== {nombre.upper()} ==========")

    respuesta = session.get(
        url,
        headers=CABECERAS,
        timeout=30,
    )
    respuesta.raise_for_status()

    datos = respuesta.json()
    eventos = datos.get("events", [])

    informe_eventos = [
        inspeccionar_evento(evento)
        for evento in eventos
    ]

    print(f"PARTIDOS ENCONTRADOS: {len(informe_eventos)}")

    for partido in informe_eventos:
        print(
            f"\nID: {partido['id_partido']} "
            f"| Fecha: {partido['fecha']}"
        )
        print(f"Partido: {partido['nombre']}")

        for competicion in partido["partidos"]:
            for equipo in competicion["equipos"]:
                print(
                    f"  {equipo['nombre']}: "
                    f"{equipo['resultado']}"
                )

            tipos = [
                enlace.get("rel")
                for enlace in competicion["enlaces"]
                if enlace.get("rel")
            ]

            if tipos:
                print(f"  Enlaces disponibles: {tipos}")

    return {
        "competicion": nombre,
        "numero_partidos": len(informe_eventos),
        "partidos": informe_eventos,
    }


def main():
    print("========== INSPECCIÓN DE PARTIDOS ESPN ==========")

    session = requests.Session()
    resultados = []

    for nombre, url in ENDPOINTS.items():
        resultados.append(
            consultar_competicion(session, nombre, url)
        )

    informe = {
        "plataforma": "ESPN",
        "fuente": "Scoreboard",
        "escritura_supabase": False,
        "competiciones": resultados,
    }

    ARCHIVO_SALIDA.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    total = sum(
        resultado["numero_partidos"]
        for resultado in resultados
    )

    print("\n========== RESUMEN ==========")
    print(f"COMPETICIONES: {len(resultados)}")
    print(f"PARTIDOS: {total}")
    print(f"INFORME: {ARCHIVO_SALIDA}")
    print("No se ha escrito nada en Supabase.")


if __name__ == "__main__":
    main()
