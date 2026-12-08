
"""
Carga real de resultados TFRRS en Supabase.

- Lee los registros nuevos de la simulación.
- Comprueba que los deportistas existen.
- Inserta por lotes de 100.
- Evita duplicados mediante deportista_id + fingerprint.
- No borra ni sobrescribe resultados históricos.
- Si no hay registros nuevos, termina correctamente.
"""

import json
import os
from pathlib import Path

import requests


DIRECTORIO = Path(__file__).resolve().parent

ENTRADA = DIRECTORIO / "simulacion_carga_tfrrs.json"
SALIDA = DIRECTORIO / "resultado_carga_tfrrs.json"

TABLA = "estadisticas_historial"
TABLA_DEP = "deportistas"
TAMANO_LOTE = 100
TIMEOUT = 45


def conectar():
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    clave = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

    if not url or not clave:
        raise RuntimeError("Faltan las credenciales de Supabase")

    sesion = requests.Session()
    sesion.headers.update({
        "apikey": clave,
        "Authorization": f"Bearer {clave}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    })

    return url, sesion


def guardar_informe(resumen):
    with open(SALIDA, "w", encoding="utf-8") as archivo:
        json.dump(resumen, archivo, ensure_ascii=False, indent=2)


def cargar_simulacion():
    if not ENTRADA.exists():
        raise FileNotFoundError(f"No existe {ENTRADA}")

    with open(ENTRADA, encoding="utf-8") as archivo:
        datos = json.load(archivo)

    if datos.get("modo") != "simulacion_sin_escritura":
        raise ValueError(
            "El informe no corresponde a una simulación válida"
        )

    if datos.get("registros_rechazados", 0) != 0:
        raise ValueError(
            "Hay registros rechazados. Se cancela la carga."
        )

    if datos.get("duplicados_en_lote", 0) != 0:
        raise ValueError(
            "Hay duplicados en el lote. Se cancela la carga."
        )

    nuevos = datos.get("nuevos", [])

    if not isinstance(nuevos, list):
        raise ValueError("'nuevos' debe ser una lista")

    if not nuevos:
        print(
            "No hay registros nuevos. "
            "Todos los resultados están ya cargados."
        )
        return []

    if len(nuevos) != datos.get("registros_nuevos"):
        raise ValueError(
            "El número de registros no coincide con el resumen"
        )

    return nuevos


def comprobar_deportistas(url, sesion, registros):
    ids = sorted({
        int(registro["deportista_id"])
        for registro in registros
    })

    encontrados = set()

    for inicio in range(0, len(ids), 100):
        lote = ids[inicio:inicio + 100]

        respuesta = sesion.get(
            f"{url}/rest/v1/{TABLA_DEP}",
            params={
                "select": "id",
                "id": "in.(" + ",".join(map(str, lote)) + ")",
            },
            timeout=TIMEOUT,
        )

        respuesta.raise_for_status()

        encontrados.update(
            int(fila["id"])
            for fila in respuesta.json()
        )

    faltantes = sorted(set(ids) - encontrados)

    if faltantes:
        raise ValueError(
            f"IDs de deportistas inexistentes: {faltantes}"
        )

    print(f"Deportistas verificados: {len(encontrados)}")


def preparar_payload(registro):
    datos_extra = dict(registro.get("datos_extra") or {})

    datos_extra.setdefault(
        "modalidad",
        registro.get("modalidad", "track_and_field"),
    )

    return {
        "deportista_id": int(registro["deportista_id"]),
        "deporte_clave": registro["deporte_clave"],
        "temporada": registro["temporada"],
        "fecha": registro.get("fecha"),
        "competicion": registro.get("competicion"),
        "prueba": registro.get("prueba"),
        "marca": registro.get("marca"),
        "valor_numerico": registro.get("valor_numerico"),
        "unidad": registro.get("unidad"),
        "puesto": registro.get("puesto"),
        "fuente": registro["fuente"],
        "url_fuente": registro.get("url_fuente"),
        "fingerprint": registro["fingerprint"],
        "datos_extra": datos_extra,
    }


def insertar_lote(url, sesion, registros):
    respuesta = sesion.post(
        f"{url}/rest/v1/{TABLA}",
        params={
            "on_conflict": "deportista_id,fingerprint",
        },
        headers={
            "Prefer": "resolution=ignore-duplicates,return=representation",
        },
        json=registros,
        timeout=TIMEOUT,
    )

    if not respuesta.ok:
        raise RuntimeError(
            f"Error HTTP {respuesta.status_code}: {respuesta.text}"
        )

    return len(respuesta.json())


def main():
    print("========== CARGA REAL TFRRS ==========")

    registros = cargar_simulacion()

    if not registros:
        resumen = {
            "registros_preparados": 0,
            "registros_insertados": 0,
            "duplicados_ignorados": 0,
            "deportistas": 0,
            "tabla": TABLA,
            "sin_borrado_historico": True,
            "estado": "sin_registros_nuevos",
        }

        guardar_informe(resumen)

        print("\n========== RESUMEN FINAL ==========")
        print("No había registros nuevos para insertar.")
        print(f"Informe: {SALIDA}")
        print("Proceso terminado correctamente.")
        return

    url, sesion = conectar()

    print(f"Registros preparados: {len(registros)}")

    comprobar_deportistas(url, sesion, registros)

    payload = [
        preparar_payload(registro)
        for registro in registros
    ]

    insertados = 0

    for inicio in range(0, len(payload), TAMANO_LOTE):
        lote = payload[inicio:inicio + TAMANO_LOTE]

        cantidad = insertar_lote(url, sesion, lote)
        insertados += cantidad

        print(
            f"Lote {inicio // TAMANO_LOTE + 1}: "
            f"{cantidad} registros insertados"
        )

    resumen = {
        "registros_preparados": len(payload),
        "registros_insertados": insertados,
        "duplicados_ignorados": len(payload) - insertados,
        "deportistas": len({
            registro["deportista_id"]
            for registro in payload
        }),
        "tabla": TABLA,
        "sin_borrado_historico": True,
        "estado": "completado",
    }

    guardar_informe(resumen)

    print("\n========== RESUMEN FINAL ==========")
    print(f"Preparados: {len(payload)}")
    print(f"Insertados: {insertados}")
    print(f"Duplicados ignorados: {len(payload) - insertados}")
    print(f"Informe: {SALIDA}")
    print("Carga terminada correctamente.")


if __name__ == "__main__":
    main()
