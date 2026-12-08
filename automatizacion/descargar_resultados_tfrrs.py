
"""
Descarga y extrae resultados de perfiles TFRRS.

- Lee coincidencias_tfrrs.json.
- Descarga cada perfil una sola vez.
- Conserva las cinco competiciones más recientes completas.
- Genera un informe JSON.
- No escribe en Supabase.
"""

import json
import time
from pathlib import Path

from conectores.tfrrs import descargar_pagina_tfrrs
from conectores.extraer_resultados_tfrrs import (
    extraer_resultados_pagina,
)


DIRECTORIO = Path(__file__).resolve().parent

ARCHIVO_ENTRADA = DIRECTORIO / "coincidencias_tfrrs.json"
ARCHIVO_SALIDA = DIRECTORIO / "resultados_tfrrs_simulacion.json"


def cargar_coincidencias():
    if not ARCHIVO_ENTRADA.exists():
        raise FileNotFoundError(
            f"No existe el archivo {ARCHIVO_ENTRADA}"
        )

    with open(ARCHIVO_ENTRADA, encoding="utf-8") as archivo:
        datos = json.load(archivo)

    if not isinstance(datos, list):
        raise ValueError(
            "El archivo de coincidencias debe contener una lista"
        )

    return datos


def descargar_y_extraer(coincidencias):
    perfiles = {}

    # Agrupar IDs que comparten una misma URL.
    for registro in coincidencias:
        url = registro.get("url_perfil")

        if not url:
            continue

        if url not in perfiles:
            perfiles[url] = {
                "url": url,
                "deportistas": [],
            }

        perfiles[url]["deportistas"].append({
            "id": registro.get("id"),
            "nombre": registro.get("nombre"),
            "universidad": registro.get("universidad"),
        })

    informes = []
    errores = []

    for numero, perfil in enumerate(
        perfiles.values(),
        start=1,
    ):
        url = perfil["url"]

        print(
            f"\n[{numero}/{len(perfiles)}] "
            f"Descargando {url}"
        )

        try:
            pagina = descargar_pagina_tfrrs(url)

            resultados = extraer_resultados_pagina(
                pagina["soup"],
                url=url,
            )

            informes.append({
                "url_perfil": url,
                "deportistas": perfil["deportistas"],
                "numero_resultados": len(resultados),
                "numero_competiciones": len({
                    (
                        resultado.get("fecha"),
                        resultado.get("competicion"),
                    )
                    for resultado in resultados
                }),
                "resultados": resultados,
            })

            print(
                f"  Resultados extraídos: {len(resultados)}"
            )

            time.sleep(0.5)

        except Exception as error:
            errores.append({
                "url_perfil": url,
                "deportistas": perfil["deportistas"],
                "error": str(error),
            })

            print(f"  ERROR: {error}")

    return informes, errores


def main():
    coincidencias = cargar_coincidencias()

    print("========== DESCARGA DE PERFILES TFRRS ==========")
    print(f"REGISTROS DE SUPABASE: {len(coincidencias)}")

    informes, errores = descargar_y_extraer(coincidencias)

    total_resultados = sum(
        informe["numero_resultados"]
        for informe in informes
    )

    total_competiciones = sum(
        informe["numero_competiciones"]
        for informe in informes
    )

    salida = {
        "perfiles_procesados": len(informes),
        "perfiles_con_error": len(errores),
        "total_resultados": total_resultados,
        "total_competiciones": total_competiciones,
        "perfiles": informes,
        "errores": errores,
    }

    with open(
        ARCHIVO_SALIDA,
        "w",
        encoding="utf-8",
    ) as archivo:
        json.dump(
            salida,
            archivo,
            ensure_ascii=False,
            indent=2,
        )

    print("\n========== RESUMEN ==========")
    print(f"PERFILES ÚNICOS: {len(informes) + len(errores)}")
    print(f"PERFILES PROCESADOS: {len(informes)}")
    print(f"PERFILES CON ERROR: {len(errores)}")
    print(f"COMPETICIONES EXTRAÍDAS: {total_competiciones}")
    print(f"RESULTADOS EXTRAÍDOS: {total_resultados}")
    print(f"INFORME: {ARCHIVO_SALIDA}")

    print(
        "\nProceso terminado. "
        "No se ha escrito nada en Supabase."
    )


if __name__ == "__main__":
    main()
