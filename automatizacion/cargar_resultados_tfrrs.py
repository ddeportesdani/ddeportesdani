"""
Carga real de resultados TFRRS en Supabase.

Exige validación y simulación aptas y coherentes.
Comprueba que los deportistas existen y son de atletismo.
Inserta por lotes de 100 con ignore-duplicates.
No actualiza ni elimina registros históricos.
"""

import json
import os
from collections import defaultdict
from pathlib import Path

import requests

DIRECTORIO = Path(__file__).resolve().parent
ARCHIVO_VALIDACION = DIRECTORIO / "validacion_resultados_tfrrs.json"
ENTRADA = DIRECTORIO / "simulacion_carga_tfrrs.json"
SALIDA = DIRECTORIO / "resultado_carga_tfrrs.json"

TABLA = "estadisticas_historial"
TABLA_DEP = "deportistas"
TAMANO_LOTE = 100
TIMEOUT = 45
IDS_EXCLUIDOS_REVISION = {839, 767, 13}


def leer_json(ruta):
    if not ruta.exists():
        raise FileNotFoundError(f"No existe el archivo: {ruta}")
    with ruta.open(encoding="utf-8") as archivo:
        return json.load(archivo)


def guardar_informe(resumen):
    with SALIDA.open("w", encoding="utf-8") as archivo:
        json.dump(resumen, archivo, ensure_ascii=False, indent=2)


def comprobar_informes():
    validacion = leer_json(ARCHIVO_VALIDACION)
    simulacion = leer_json(ENTRADA)

    if not isinstance(validacion, dict) or not isinstance(simulacion, dict):
        raise ValueError("Los informes de validación/simulación no son objetos JSON")

    if validacion.get("apto_para_carga") is not True:
        raise ValueError("La validación TFRRS no es apta. Se cancela la escritura.")

    if simulacion.get("modo") != "simulacion_sin_escritura":
        raise ValueError("El informe no corresponde a una simulación sin escritura")

    if simulacion.get("validacion_previa_apta") is not True:
        raise ValueError("La simulación no acredita una validación previa apta")

    if simulacion.get("apto_para_carga") is not True:
        raise ValueError("La simulación no está marcada como apta para carga")

    nuevos = simulacion.get("nuevos")
    existentes = simulacion.get("existentes")
    duplicados = simulacion.get("duplicados")
    errores = simulacion.get("errores")

    for nombre, lista in (
        ("nuevos", nuevos),
        ("existentes", existentes),
        ("duplicados", duplicados),
        ("errores", errores),
    ):
        if not isinstance(lista, list):
            raise ValueError(f"'{nombre}' debe ser una lista")

    if not nuevos and not existentes:
        raise ValueError("La simulación no contiene resultados preparados")

    if len(duplicados) != 0 or len(errores) != 0:
        raise ValueError("La simulación contiene duplicados o errores")

    if simulacion.get("registros_nuevos") != len(nuevos):
        raise ValueError("El contador de registros nuevos no coincide")

    if simulacion.get("registros_ya_existentes") != len(existentes):
        raise ValueError("El contador de registros existentes no coincide")

    if simulacion.get("duplicados_en_lote") != len(duplicados):
        raise ValueError("El contador de duplicados no coincide")

    if simulacion.get("registros_rechazados") != len(errores):
        raise ValueError("El contador de errores no coincide")

    preparados_declarados = simulacion.get("resultados_preparados")
    if preparados_declarados != len(nuevos) + len(existentes):
        raise ValueError("El total preparado no coincide con nuevos + existentes")

    if simulacion.get("perfiles_analizados") != validacion.get("perfiles_analizados"):
        raise ValueError("La simulación y validación corresponden a distintos perfiles")

    if validacion.get("resultados_analizados") < preparados_declarados:
        raise ValueError("Hay más resultados preparados que resultados validados")

    return simulacion, nuevos


def conectar():
    url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    clave = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not url or not clave:
        raise RuntimeError("Faltan SUPABASE_URL o SUPABASE_SERVICE_ROLE_KEY")

    sesion = requests.Session()
    sesion.headers.update({
        "apikey": clave,
        "Authorization": f"Bearer {clave}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    })
    return url, sesion


def validar_registros(registros):
    fingerprints = set()
    obligatorios = (
        "deportista_id",
        "deporte_clave",
        "temporada",
        "fuente",
        "fingerprint",
    )

    for numero, registro in enumerate(registros, start=1):
        if not isinstance(registro, dict):
            raise ValueError(f"Registro {numero}: formato incorrecto")

        for campo in obligatorios:
            if registro.get(campo) in (None, ""):
                raise ValueError(f"Registro {numero}: falta el campo {campo}")

        try:
            deportista_id = int(registro["deportista_id"])
        except (TypeError, ValueError):
            raise ValueError(f"Registro {numero}: deportista_id no válido")

        if deportista_id <= 0:
            raise ValueError(f"Registro {numero}: deportista_id debe ser positivo")
        if deportista_id in IDS_EXCLUIDOS_REVISION:
            raise ValueError(
                f"Registro {numero}: ID {deportista_id} excluido para revisión manual"
            )
        registro["deportista_id"] = deportista_id

        fingerprint = registro.get("fingerprint")
        if not isinstance(fingerprint, str) or not fingerprint.strip():
            raise ValueError(f"Registro {numero}: fingerprint vacío o inválido")
        registro["fingerprint"] = fingerprint.strip()

        extra = registro.get("datos_extra")
        if extra is None:
            registro["datos_extra"] = {}
        elif not isinstance(extra, dict):
            raise ValueError(f"Registro {numero}: datos_extra debe ser un objeto")

        clave = (deportista_id, registro["fingerprint"])
        if clave in fingerprints:
            raise ValueError(
                f"Duplicado dentro del lote: deportista {deportista_id}, "
                f"fingerprint {registro['fingerprint']}"
            )
        fingerprints.add(clave)


def es_atletismo(deporte):
    texto = str(deporte or "").strip().lower()
    return (
        "atlet" in texto
        or "track" in texto
        or "field" in texto
        or "cross country" in texto
    )


def comprobar_deportistas(url, sesion, registros):
    ids = sorted({int(r["deportista_id"]) for r in registros})
    encontrados = {}

    for inicio in range(0, len(ids), TAMANO_LOTE):
        lote = ids[inicio:inicio + TAMANO_LOTE]
        respuesta = sesion.get(
            f"{url}/rest/v1/{TABLA_DEP}",
            params={
                "select": "id,nombre,apellido,universidad,deporte",
                "id": "in.(" + ",".join(map(str, lote)) + ")",
            },
            timeout=TIMEOUT,
        )
        respuesta.raise_for_status()
        filas = respuesta.json()
        if not isinstance(filas, list):
            raise RuntimeError("Respuesta inesperada al consultar deportistas")
        for fila in filas:
            encontrados[int(fila["id"])] = fila

    faltantes = sorted(set(ids) - set(encontrados))
    if faltantes:
        raise ValueError(f"IDs de deportistas inexistentes: {faltantes}")

    incorrectos = [
        {"id": identificador, "deporte": deportista.get("deporte")}
        for identificador, deportista in encontrados.items()
        if not es_atletismo(deportista.get("deporte"))
    ]
    if incorrectos:
        raise ValueError(
            "Hay deportistas que no pertenecen a atletismo: "
            + json.dumps(incorrectos, ensure_ascii=False)
        )

    print(f"Deportistas verificados: {len(encontrados)}")
    return encontrados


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
        params={"on_conflict": "deportista_id,fingerprint"},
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
    contenido = respuesta.json()
    if not isinstance(contenido, list):
        raise RuntimeError(
            "Supabase no ha devuelto una lista de registros insertados"
        )
    return contenido


def crear_resumen_por_deportista(registros):
    resumen = defaultdict(int)
    for registro in registros:
        resumen[int(registro["deportista_id"])] += 1
    return dict(sorted(resumen.items()))


def main():
    print("========== CARGA REAL TFRRS ==========")
    simulacion, registros = comprobar_informes()
    validar_registros(registros)

    print(f"Registros preparados para insertar: {len(registros)}")
    print("Validación y simulación comprobadas.")

    # Cero nuevos puede significar que todos los resultados ya estaban
    # en Supabase. Es una ejecución válida, pero no requiere escritura.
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
        print("No hay registros nuevos. No se ha escrito en Supabase.")
        return

    url, sesion = conectar()
    deportistas_verificados = comprobar_deportistas(url, sesion, registros)
    payload = [preparar_payload(registro) for registro in registros]

    insertados = 0
    insertados_por_id = defaultdict(int)

    for inicio in range(0, len(payload), TAMANO_LOTE):
        lote = payload[inicio:inicio + TAMANO_LOTE]
        filas_insertadas = insertar_lote(url, sesion, lote)
        cantidad = len(filas_insertadas)
        insertados += cantidad

        for fila in filas_insertadas:
            insertados_por_id[int(fila["deportista_id"])] += 1

        numero_lote = inicio // TAMANO_LOTE + 1
        print(f"Lote {numero_lote}: {cantidad} insertados de {len(lote)} preparados")

    preparados_por_id = crear_resumen_por_deportista(payload)

    resumen = {
        "registros_preparados": len(payload),
        "registros_insertados": insertados,
        "duplicados_ignorados": len(payload) - insertados,
        "deportistas": len(preparados_por_id),
        "deportistas_verificados": len(deportistas_verificados),
        "registros_por_deportista": {
            str(k): v for k, v in preparados_por_id.items()
        },
        "insertados_por_deportista": {
            str(k): v for k, v in sorted(insertados_por_id.items())
        },
        "tabla": TABLA,
        "sin_borrado_historico": True,
        "estado": "completado",
    }

    guardar_informe(resumen)
    print("\n========== RESUMEN FINAL ==========")
    print(f"Preparados: {len(payload)}")
    print(f"Insertados: {insertados}")
    print(f"Duplicados ignorados: {len(payload) - insertados}")
    print(f"Deportistas: {len(preparados_por_id)}")
    print(f"Informe: {SALIDA}")
    print("Carga terminada correctamente.")


if __name__ == "__main__":
    main()
