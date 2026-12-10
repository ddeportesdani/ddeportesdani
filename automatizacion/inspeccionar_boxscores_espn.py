
"""
Inspección de box scores ESPN para DDeportes Dani.

Prueba un partido masculino y otro femenino.
Guarda las respuestas JSON originales.
Inspecciona la estructura de estadísticas individuales.

No escribe en Supabase.
"""

import json
from pathlib import Path

import requests


DIRECTORIO = Path(__file__).resolve().parent

PARTIDOS = {
    "masculino": {
        "id": "401921886",
        "url": (
            "https://site.api.espn.com/apis/site/v2/"
            "sports/basketball/mens-college-basketball/summary"
        ),
    },
    "femenino": {
        "id": "401906086",
        "url": (
            "https://site.api.espn.com/apis/site/v2/"
            "sports/basketball/womens-college-basketball/summary"
        ),
    },
}

CABECERAS = {
    "User-Agent": "DDeportesDani-DataInspection/1.0",
    "Accept": "application/json",
}


def inspeccionar_estructura(objeto, ruta="$", nivel=0, max_nivel=7):
    encontrados = []

    if nivel >= max_nivel:
        return encontrados

    if isinstance(objeto, dict):
        for clave, valor in objeto.items():
            nueva_ruta = f"{ruta}.{clave}"

            if clave.lower() in ("athletes", "players"):
                if isinstance(valor, list):
                    muestra = valor[0] if valor else {}

                    encontrados.append({
                        "ruta": nueva_ruta,
                        "numero_elementos": len(valor),
                        "claves_primer_elemento": (
                            list(muestra.keys())
                            if isinstance(muestra, dict)
                            else []
                        ),
                    })

            encontrados.extend(
                inspeccionar_estructura(
                    valor,
                    nueva_ruta,
                    nivel + 1,
                    max_nivel,
                )
            )

    elif isinstance(objeto, list):
        for indice, elemento in enumerate(objeto[:10]):
            encontrados.extend(
                inspeccionar_estructura(
                    elemento,
                    f"{ruta}[{indice}]",
                    nivel + 1,
                    max_nivel,
                )
            )

    return encontrados


def extraer_nombres_jugadores(objeto, nombres=None, nivel=0):
    if nombres is None:
        nombres = set()

    if nivel > 10:
        return nombres

    if isinstance(objeto, dict):
        atleta = objeto.get("athlete")

        if isinstance(atleta, dict):
            nombre = (
                atleta.get("displayName")
                or atleta.get("fullName")
                or atleta.get("shortName")
            )
            if nombre:
                nombres.add(nombre)

        for valor in objeto.values():
            extraer_nombres_jugadores(
                valor,
                nombres,
                nivel + 1,
            )

    elif isinstance(objeto, list):
        for elemento in objeto:
            extraer_nombres_jugadores(
                elemento,
                nombres,
                nivel + 1,
            )

    return nombres


def consultar_boxscore(session, sexo, configuracion):
    partido_id = configuracion["id"]
    url = configuracion["url"]

    print(f"\n========== {sexo.upper()} ==========")
    print(f"PARTIDO: {partido_id}")

    resultado = {
        "sexo": sexo,
        "partido_id": partido_id,
        "codigo_http": None,
        "json_valido": False,
        "claves_principales": [],
        "estructuras_jugadores": [],
        "numero_jugadores_detectados": 0,
        "nombres_jugadores": [],
        "error": None,
    }

    try:
        respuesta = session.get(
            url,
            params={"event": partido_id},
            headers=CABECERAS,
            timeout=30,
        )

        resultado["codigo_http"] = respuesta.status_code
        respuesta.raise_for_status()

        datos = respuesta.json()

        if not isinstance(datos, dict):
            raise ValueError("La respuesta JSON no es un objeto")

        resultado["json_valido"] = True
        resultado["claves_principales"] = list(datos.keys())

        estructuras = inspeccionar_estructura(datos)
        nombres = sorted(extraer_nombres_jugadores(datos))

        resultado["estructuras_jugadores"] = estructuras
        resultado["numero_jugadores_detectados"] = len(nombres)
        resultado["nombres_jugadores"] = nombres

        archivo_json = (
            DIRECTORIO /
            f"espn_boxscore_{sexo}.json"
        )

        archivo_json.write_text(
            json.dumps(
                datos,
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        resultado["archivo_json"] = str(archivo_json)

        print("JSON CORRECTO")
        print(f"CLAVES: {resultado['claves_principales']}")
        print(f"JUGADORES DETECTADOS: {len(nombres)}")

        for estructura in estructuras:
            print(
                f"\nESTRUCTURA: {estructura['ruta']}"
            )
            print(
                "ELEMENTOS: "
                f"{estructura['numero_elementos']}"
            )
            print(
                "CLAVES: "
                f"{estructura['claves_primer_elemento']}"
            )

        for nombre in nombres[:15]:
            print(f"  - {nombre}")

    except (requests.RequestException, ValueError) as error:
        resultado["error"] = str(error)
        print(f"ERROR: {error}")

    return resultado


def main():
    print("========== INSPECCIÓN BOX SCORES ESPN ==========")

    session = requests.Session()
    resultados = []

    for sexo, configuracion in PARTIDOS.items():
        resultados.append(
            consultar_boxscore(
                session,
                sexo,
                configuracion,
            )
        )

    informe = {
        "plataforma": "ESPN",
        "fuente": "Summary / Box Score",
        "escritura_supabase": False,
        "partidos_inspeccionados": len(resultados),
        "resultados": resultados,
    }

    archivo_informe = (
        DIRECTORIO / "espn_inspeccion_boxscores.json"
    )

    archivo_informe.write_text(
        json.dumps(
            informe,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    correctos = sum(
        1 for resultado in resultados
        if resultado["json_valido"]
    )

    print("\n========== RESUMEN ==========")
    print(f"PARTIDOS: {len(resultados)}")
    print(f"RESPUESTAS JSON CORRECTAS: {correctos}")
    print(f"INFORME: {archivo_informe}")
    print("No se ha escrito nada en Supabase.")


if __name__ == "__main__":
    main()
