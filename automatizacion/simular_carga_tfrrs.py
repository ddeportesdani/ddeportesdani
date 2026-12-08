
"""
Simulación de carga masiva TFRRS en Supabase.

Consulta los fingerprints existentes mediante la API REST.
NO inserta, actualiza ni elimina registros.
"""

import json
import os
from pathlib import Path

import requests

from conectores.atletismo import normalizar_resultado


DIRECTORIO = Path(__file__).resolve().parent

ARCHIVO_ENTRADA = DIRECTORIO / "resultados_tfrrs_simulacion.json"
ARCHIVO_SALIDA = DIRECTORIO / "simulacion_carga_tfrrs.json"

TABLA = "estadisticas_historial"
TAMANO_PAGINA = 1000
TIMEOUT = 30


def cargar_resultados():
    if not ARCHIVO_ENTRADA.exists():
        raise FileNotFoundError(
            f"No existe el archivo: {ARCHIVO_ENTRADA}"
        )

    with open(ARCHIVO_ENTRADA, encoding="utf-8") as archivo:
        return json.load(archivo)


def crear_sesion():
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    clave = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

    if not url or not clave:
        raise RuntimeError(
            "Faltan SUPABASE_URL o SUPABASE_SERVICE_ROLE_KEY"
        )

    sesion = requests.Session()
    sesion.headers.update({
        "apikey": clave,
        "Authorization": f"Bearer {clave}",
        "Accept": "application/json",
    })

    return url, sesion


def obtener_fingerprints(url, sesion, deportista_id):
    fingerprints = set()
    inicio = 0

    while True:
        respuesta = sesion.get(
            f"{url}/rest/v1/{TABLA}",
            params={
                "select": "fingerprint",
                "deportista_id": f"eq.{deportista_id}",
                "limit": TAMANO_PAGINA,
                "offset": inicio,
            },
            timeout=TIMEOUT,
        )

        respuesta.raise_for_status()
        filas = respuesta.json()

        for fila in filas:
            if fila.get("fingerprint"):
                fingerprints.add(fila["fingerprint"])

        if len(filas) < TAMANO_PAGINA:
            break

        inicio += TAMANO_PAGINA

    return fingerprints


def preparar_registros(informe):
    preparados = []
    errores = []

    for perfil in informe.get("perfiles", []):
        url_perfil = perfil.get("url_perfil")

        for deportista in perfil.get("deportistas", []):
            deportista_id = deportista.get("id")

            if deportista_id is None:
                errores.append({
                    "tipo": "sin_deportista_id",
                    "url": url_perfil,
                    "deportista": deportista,
                })
                continue

            for resultado in perfil.get("resultados", []):
                datos = dict(resultado)

                datos["fuente"] = datos.get("fuente") or "TFRRS"
                datos["url_fuente"] = (
                    datos.get("url_fuente") or url_perfil
                )
                datos["nombre_deportista"] = (
                    datos.get("nombre_deportista")
                    or deportista.get("nombre")
                )

                try:
                    normalizado = normalizar_resultado(datos)
                    normalizado["deportista_id"] = int(deportista_id)

                    preparados.append(normalizado)

                except (ValueError, TypeError, KeyError) as error:
                    errores.append({
                        "tipo": "resultado_rechazado",
                        "deportista_id": deportista_id,
                        "nombre": deportista.get("nombre"),
                        "competicion": resultado.get("competicion"),
                        "prueba": resultado.get("prueba"),
                        "error": str(error),
                    })

    return preparados, errores


def simular(url, sesion, preparados):
    ids = sorted({
        registro["deportista_id"]
        for registro in preparados
    })

    existentes_por_id = {}

    for numero, deportista_id in enumerate(ids, start=1):
        print(
            f"Consultando deportista {numero}/{len(ids)} "
            f"(ID {deportista_id})"
        )

        existentes_por_id[deportista_id] = obtener_fingerprints(
            url,
            sesion,
            deportista_id,
        )

    nuevos = []
    existentes = []
    duplicados = []
    vistos = set()

    for registro in preparados:
        clave = (
            registro["deportista_id"],
            registro["fingerprint"],
        )

        if clave in vistos:
            duplicados.append(registro)
            continue

        vistos.add(clave)

        if registro["fingerprint"] in existentes_por_id[
            registro["deportista_id"]
        ]:
            existentes.append(registro)
        else:
            nuevos.append(registro)

    return nuevos, existentes, duplicados


def main():
    print("========== SIMULACIÓN DE CARGA TFRRS ==========")

    informe = cargar_resultados()

    url, sesion = crear_sesion()

    print("Conexión REST preparada.")
    print("Normalizando resultados...")

    preparados, errores = preparar_registros(informe)

    print(f"Resultados preparados: {len(preparados)}")
    print(f"Resultados rechazados: {len(errores)}")

    print("Consultando Supabase...")

    nuevos, existentes, duplicados = simular(
        url,
        sesion,
        preparados,
    )

    resumen = {
        "modo": "simulacion_sin_escritura",
        "perfiles_analizados": len(informe.get("perfiles", [])),
        "resultados_preparados": len(preparados),
        "registros_nuevos": len(nuevos),
        "registros_ya_existentes": len(existentes),
        "duplicados_en_lote": len(duplicados),
        "registros_rechazados": len(errores),
        "deportistas": len({
            registro["deportista_id"]
            for registro in preparados
        }),
        "nuevos": nuevos,
        "existentes": existentes,
        "duplicados": duplicados,
        "errores": errores,
    }

    with open(ARCHIVO_SALIDA, "w", encoding="utf-8") as archivo:
        json.dump(
            resumen,
            archivo,
            ensure_ascii=False,
            indent=2,
        )

    print("\n========== RESUMEN ==========")
    print(f"Resultados preparados: {len(preparados)}")
    print(f"Registros nuevos: {len(nuevos)}")
    print(f"Ya existentes: {len(existentes)}")
    print(f"Duplicados: {len(duplicados)}")
    print(f"Rechazados: {len(errores)}")
    print(f"Deportistas asociados: {resumen['deportistas']}")
    print(f"Informe: {ARCHIVO_SALIDA}")
    print("\nSIMULACIÓN TERMINADA. NO SE HA ESCRITO EN SUPABASE.")


if __name__ == "__main__":
    main()
