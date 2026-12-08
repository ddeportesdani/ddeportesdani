
"""
Simulación de carga masiva de resultados TFRRS en Supabase.

- Lee resultados_tfrrs_simulacion.json.
- Asocia cada resultado con su deportista_id.
- Reutiliza el normalizador y fingerprint de atletismo.py.
- Consulta los fingerprints existentes en Supabase.
- Clasifica registros nuevos, existentes y rechazados.
- NO escribe ni modifica datos en Supabase.
"""

import json
import os
from pathlib import Path
from collections import Counter

from supabase import create_client
from conectores.atletismo import normalizar_resultado


DIRECTORIO = Path(__file__).resolve().parent

ARCHIVO_ENTRADA = DIRECTORIO / "resultados_tfrrs_simulacion.json"
ARCHIVO_SALIDA = DIRECTORIO / "simulacion_carga_tfrrs.json"

TABLA = "estadisticas_historial"
TAMANO_PAGINA = 1000


def cargar_resultados():
    if not ARCHIVO_ENTRADA.exists():
        raise FileNotFoundError(
            f"No existe el archivo: {ARCHIVO_ENTRADA}"
        )

    with open(ARCHIVO_ENTRADA, encoding="utf-8") as archivo:
        return json.load(archivo)


def conectar_supabase():
    url = os.environ.get("SUPABASE_URL")
    clave = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

    if not url or not clave:
        raise RuntimeError(
            "Faltan SUPABASE_URL o SUPABASE_SERVICE_ROLE_KEY"
        )

    return create_client(url, clave)


def obtener_fingerprints(supabase, deportista_id):
    """Consulta todos los fingerprints históricos de un deportista."""

    fingerprints = set()
    inicio = 0

    while True:
        respuesta = (
            supabase.table(TABLA)
            .select("fingerprint")
            .eq("deportista_id", deportista_id)
            .range(inicio, inicio + TAMANO_PAGINA - 1)
            .execute()
        )

        filas = respuesta.data or []

        for fila in filas:
            if fila.get("fingerprint"):
                fingerprints.add(fila["fingerprint"])

        if len(filas) < TAMANO_PAGINA:
            break

        inicio += TAMANO_PAGINA

    return fingerprints


def preparar_registros(informe):
    """Normaliza resultados y conserva la asociación con cada ID."""

    preparados = []
    errores = []

    for perfil in informe.get("perfiles", []):
        url = perfil.get("url_perfil")

        for deportista in perfil.get("deportistas", []):
            deportista_id = deportista.get("id")

            if deportista_id is None:
                errores.append({
                    "tipo": "sin_deportista_id",
                    "url": url,
                    "deportista": deportista,
                })
                continue

            for resultado in perfil.get("resultados", []):
                datos = dict(resultado)

                datos["fuente"] = datos.get("fuente") or "TFRRS"
                datos["url_fuente"] = (
                    datos.get("url_fuente") or url
                )
                datos["nombre_deportista"] = (
                    datos.get("nombre_deportista")
                    or deportista.get("nombre")
                )

                try:
                    normalizado = normalizar_resultado(datos)

                    normalizado["deportista_id"] = int(
                        deportista_id
                    )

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


def simular(supabase, preparados):
    """Compara los resultados preparados con los fingerprints existentes."""

    ids = sorted({
        registro["deportista_id"]
        for registro in preparados
    })

    existentes_por_id = {}

    for deportista_id in ids:
        existentes_por_id[deportista_id] = obtener_fingerprints(
            supabase,
            deportista_id,
        )

    nuevos = []
    existentes = []
    duplicados_lote = []

    vistos = set()

    for registro in preparados:
        clave = (
            registro["deportista_id"],
            registro["fingerprint"],
        )

        if clave in vistos:
            duplicados_lote.append(registro)
            continue

        vistos.add(clave)

        if registro["fingerprint"] in existentes_por_id[
            registro["deportista_id"]
        ]:
            existentes.append(registro)
        else:
            nuevos.append(registro)

    return nuevos, existentes, duplicados_lote


def main():
    print("========== SIMULACIÓN DE CARGA TFRRS ==========")

    informe = cargar_resultados()

    print("Conectando con Supabase...")
    supabase = conectar_supabase()

    print("Preparando resultados...")
    preparados, errores = preparar_registros(informe)

    print(f"Registros preparados: {len(preparados)}")
    print(f"Registros rechazados: {len(errores)}")

    print("Consultando fingerprints existentes...")
    nuevos, existentes, duplicados = simular(
        supabase,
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

    with open(
        ARCHIVO_SALIDA,
        "w",
        encoding="utf-8",
    ) as archivo:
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
    print(f"Duplicados en el lote: {len(duplicados)}")
    print(f"Rechazados: {len(errores)}")
    print(f"Deportistas asociados: {resumen['deportistas']}")
    print(f"Informe: {ARCHIVO_SALIDA}")

    print("\nSIMULACIÓN TERMINADA.")
    print("No se ha escrito ni modificado nada en Supabase.")


if __name__ == "__main__":
    main()
