"""
Descarga y extrae resultados de perfiles TFRRS.

- Lee coincidencias_tfrrs.json recién generado por el cruce de rosters.
- Exige asociaciones individuales y uno-a-uno.
- Mantiene excluidos los tres perfiles pendientes de revisión.
- Descarga cada perfil una sola vez.
- Conserva las cinco competiciones más recientes COMPLETAS por deportista.
- No escribe en Supabase.
"""

import json
import re
import time
from datetime import date
from pathlib import Path

from conectores.tfrrs import descargar_pagina_tfrrs
from conectores.extraer_resultados_tfrrs import extraer_resultados_pagina


DIRECTORIO = Path(__file__).resolve().parent
ARCHIVO_ENTRADA = DIRECTORIO / "coincidencias_tfrrs.json"
ARCHIVO_SALIDA = DIRECTORIO / "resultados_tfrrs_simulacion.json"

LIMITE_COMPETICIONES = 5

# Coincidencias en otra universidad que deben seguir pendientes de revisión.
IDS_EXCLUIDOS_REVISION = {839, 767, 13}


def cargar_coincidencias():
    if not ARCHIVO_ENTRADA.exists():
        raise FileNotFoundError(f"No existe el archivo {ARCHIVO_ENTRADA}")

    with ARCHIVO_ENTRADA.open(encoding="utf-8") as archivo:
        datos = json.load(archivo)

    if not isinstance(datos, list):
        raise ValueError("coincidencias_tfrrs.json debe contener una lista")

    if not datos:
        raise ValueError(
            "CERO COINCIDENCIAS: se cancela la descarga. "
            "Comprueba la salida de cruzar_rosters_tfrrs.py."
        )

    return datos


def validar_asociaciones(coincidencias):
    ids_vistos = set()
    urls_vistas = set()

    for numero, registro in enumerate(coincidencias, start=1):
        if not isinstance(registro, dict):
            raise ValueError(f"Coincidencia {numero}: no es un objeto JSON")

        try:
            deportista_id = int(registro.get("id"))
        except (TypeError, ValueError):
            raise ValueError(f"Coincidencia {numero}: ID inválido")

        url = str(registro.get("url_perfil") or "").strip()

        if deportista_id <= 0:
            raise ValueError(f"Coincidencia {numero}: ID no positivo")

        if deportista_id in IDS_EXCLUIDOS_REVISION:
            raise ValueError(
                f"El ID {deportista_id} está excluido por revisión manual."
            )

        if not url.startswith("https://www.tfrrs.org/athletes/"):
            raise ValueError(
                f"Coincidencia {numero}: URL TFRRS no válida: {url}"
            )

        if deportista_id in ids_vistos:
            raise ValueError(
                f"El deportista {deportista_id} aparece en más de un perfil."
            )

        if url in urls_vistas:
            raise ValueError(
                f"La URL {url} está asignada a más de un deportista."
            )

        ids_vistos.add(deportista_id)
        urls_vistas.add(url)

    return len(ids_vistos)


def clave_competicion(resultado):
    fecha = str(resultado.get("fecha") or "").strip()
    competicion = re.sub(
        r"\s+", " ", str(resultado.get("competicion") or "").strip().lower()
    )
    return fecha, competicion


def fecha_orden(fecha):
    try:
        return date.fromisoformat(str(fecha).strip())
    except (TypeError, ValueError):
        return date.min


def seleccionar_cinco_competiciones(resultados, limite=LIMITE_COMPETICIONES):
    """
    Agrupa todas las pruebas/rondas de cada competición y conserva las
    cinco competiciones con fecha más reciente. Nunca limita marcas sueltas.
    """
    grupos = {}

    for resultado in resultados:
        clave = clave_competicion(resultado)
        if not clave[0] or not clave[1]:
            # Se conserva para que la validación posterior detecte los campos
            # obligatorios vacíos; no se descarta silenciosamente.
            clave = (clave[0], clave[1], f"sin_clave_{len(grupos)}")

        grupos.setdefault(clave, []).append(resultado)

    ordenados = sorted(
        grupos.items(),
        key=lambda item: (
            fecha_orden(item[0][0]),
            item[0][1],
        ),
        reverse=True,
    )

    seleccionados = ordenados[:limite]
    return [resultado for _, grupo in seleccionados for resultado in grupo]


def descargar_y_extraer(coincidencias):
    informes = []
    errores = []

    for numero, registro in enumerate(coincidencias, start=1):
        url = registro["url_perfil"]
        deportista = {
            "id": int(registro["id"]),
            "nombre": registro.get("nombre"),
            "universidad": registro.get("universidad"),
        }

        print(f"\n[{numero}/{len(coincidencias)}] Descargando {url}")

        try:
            pagina = descargar_pagina_tfrrs(url)
            resultados_brutos = extraer_resultados_pagina(
                pagina["soup"],
                url=url,
            )

            resultados = seleccionar_cinco_competiciones(resultados_brutos)

            competiciones = {
                clave_competicion(resultado)
                for resultado in resultados
            }

            informes.append({
                "url_perfil": url,
                "deportistas": [deportista],
                "numero_resultados": len(resultados),
                "numero_competiciones": len(competiciones),
                "resultados": resultados,
            })

            print(
                f"  Competiciones conservadas: {len(competiciones)}; "
                f"resultados conservados: {len(resultados)}"
            )
            time.sleep(0.5)

        except Exception as error:
            errores.append({
                "url_perfil": url,
                "deportistas": [deportista],
                "error": str(error),
            })
            print(f"  ERROR: {error}")

    return informes, errores


def main():
    coincidencias = cargar_coincidencias()
    deportistas_unicos = validar_asociaciones(coincidencias)

    print("========== DESCARGA DE PERFILES TFRRS ==========")
    print(f"COINCIDENCIAS RECIBIDAS: {len(coincidencias)}")
    print(f"DEPORTISTAS ÚNICOS: {deportistas_unicos}")

    informes, errores = descargar_y_extraer(coincidencias)

    total_resultados = sum(x["numero_resultados"] for x in informes)
    total_competiciones = sum(x["numero_competiciones"] for x in informes)

    salida = {
        "perfiles_solicitados": len(coincidencias),
        "perfiles_procesados": len(informes),
        "perfiles_con_error": len(errores),
        "total_resultados": total_resultados,
        "total_competiciones": total_competiciones,
        "limite_competiciones_por_deportista": LIMITE_COMPETICIONES,
        "perfiles": informes,
        "errores": errores,
    }

    with ARCHIVO_SALIDA.open("w", encoding="utf-8") as archivo:
        json.dump(salida, archivo, ensure_ascii=False, indent=2)

    print("\n========== RESUMEN ==========")
    print(f"PERFILES SOLICITADOS: {len(coincidencias)}")
    print(f"PERFILES PROCESADOS: {len(informes)}")
    print(f"PERFILES CON ERROR: {len(errores)}")
    print(f"COMPETICIONES CONSERVADAS: {total_competiciones}")
    print(f"RESULTADOS CONSERVADOS: {total_resultados}")
    print(f"INFORME: {ARCHIVO_SALIDA}")

    if errores:
        raise SystemExit(
            "La descarga ha tenido errores. Se bloquea la validación/carga."
        )

    if not informes or total_resultados == 0 or total_competiciones == 0:
        raise SystemExit(
            "No se han extraído resultados. Se bloquea la carga."
        )

    print("\nDescarga terminada. No se ha escrito en Supabase.")


if __name__ == "__main__":
    main()
