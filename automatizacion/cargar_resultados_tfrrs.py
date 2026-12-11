
"""
Carga real de resultados TFRRS en Supabase.

- Exige una simulación validada y apta para carga.
- Comprueba que los deportistas existen y son de atletismo.
- Inserta por lotes de 100.
- Evita duplicados mediante deportista_id + fingerprint.
- No actualiza ni elimina registros históricos.
- Permite repetir la ejecución si una carga queda interrumpida.
- Genera un informe detallado por deportista.
- Comprueba expresamente Naiara García Moreno (ID 1651).
"""

import json
import os
from collections import defaultdict
from pathlib import Path

import requests


DIRECTORIO = Path(__file__).resolve().parent

ENTRADA = DIRECTORIO / "simulacion_carga_tfrrs.json"
SALIDA = DIRECTORIO / "resultado_carga_tfrrs.json"

TABLA = "estadisticas_historial"
TABLA_DEP = "deportistas"

TAMANO_LOTE = 100
TIMEOUT = 45

ID_NAIARA = 1651


def conectar():
    url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    clave = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()

    if not url or not clave:
        raise RuntimeError(
            "Faltan SUPABASE_URL o SUPABASE_SERVICE_ROLE_KEY"
        )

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
        json.dump(
            resumen,
            archivo,
            ensure_ascii=False,
            indent=2,
        )


def cargar_simulacion():
    if not ENTRADA.exists():
        raise FileNotFoundError(
            f"No existe el archivo: {ENTRADA}"
        )

    with open(ENTRADA, encoding="utf-8") as archivo:
        datos = json.load(archivo)

    if not isinstance(datos, dict):
        raise ValueError(
            "El archivo de simulación no contiene un objeto válido"
        )

    if datos.get("modo") != "simulacion_sin_escritura":
        raise ValueError(
            "El informe no corresponde a una simulación válida"
        )

    if datos.get("apto_para_carga") is not True:
        raise ValueError(
            "La simulación no está marcada como apta para carga. "
            "Se cancela la escritura."
        )

    if datos.get("registros_rechazados") != 0:
        raise ValueError(
            "Hay registros rechazados. Se cancela la carga."
        )

    if datos.get("duplicados_en_lote") != 0:
        raise ValueError(
            "Hay duplicados en el lote. Se cancela la carga."
        )

    nuevos = datos.get("nuevos", [])
    existentes = datos.get("existentes", [])
    duplicados = datos.get("duplicados", [])
    errores = datos.get("errores", [])

    if not isinstance(nuevos, list):
        raise ValueError("'nuevos' debe ser una lista")

    if not isinstance(existentes, list):
        raise ValueError("'existentes' debe ser una lista")

    if not isinstance(duplicados, list):
        raise ValueError("'duplicados' debe ser una lista")

    if not isinstance(errores, list):
        raise ValueError("'errores' debe ser una lista")

    if len(nuevos) != datos.get("registros_nuevos"):
        raise ValueError(
            "El número de registros nuevos no coincide con el resumen"
        )

    if len(existentes) != datos.get("registros_ya_existentes"):
        raise ValueError(
            "El número de registros existentes no coincide con el resumen"
        )

    if len(duplicados) != datos.get("duplicados_en_lote"):
        raise ValueError(
            "El número de duplicados no coincide con el resumen"
        )

    if len(errores) != datos.get("registros_rechazados"):
        raise ValueError(
            "El número de errores no coincide con el resumen"
        )

    return datos, nuevos


def validar_registros(registros):
    fingerprints = set()

    obligatorios = [
        "deportista_id",
        "deporte_clave",
        "temporada",
        "fuente",
        "fingerprint",
    ]

    for numero, registro in enumerate(registros, start=1):
        if not isinstance(registro, dict):
            raise ValueError(
                f"Registro {numero}: formato incorrecto"
            )

        for campo in obligatorios:
            if registro.get(campo) in (None, ""):
                raise ValueError(
                    f"Registro {numero}: falta el campo {campo}"
                )

        try:
            deportista_id = int(registro["deportista_id"])
        except (TypeError, ValueError):
            raise ValueError(
                f"Registro {numero}: deportista_id no válido"
            )

        if deportista_id <= 0:
            raise ValueError(
                f"Registro {numero}: deportista_id debe ser positivo"
            )

        registro["deportista_id"] = deportista_id

        if not isinstance(registro["fingerprint"], str):
            raise ValueError(
                f"Registro {numero}: fingerprint debe ser texto"
            )

        fingerprint = registro["fingerprint"].strip()

        if not fingerprint:
            raise ValueError(
                f"Registro {numero}: fingerprint vacío"
            )

        registro["fingerprint"] = fingerprint

        if not isinstance(registro["datos_extra"], dict):
            if registro.get("datos_extra") is None:
                registro["datos_extra"] = {}
            else:
                raise ValueError(
                    f"Registro {numero}: datos_extra debe ser un objeto"
                )

        clave = (deportista_id, fingerprint)

        if clave in fingerprints:
            raise ValueError(
                "Duplicado dentro del lote: "
                f"deportista {deportista_id}, "
                f"fingerprint {fingerprint}"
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
    ids = sorted({
        int(registro["deportista_id"])
        for registro in registros
    })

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
            raise RuntimeError(
                "Respuesta inesperada al consultar deportistas"
            )

        for fila in filas:
            encontrados[int(fila["id"])] = fila

    faltantes = sorted(set(ids) - set(encontrados))

    if faltantes:
        raise ValueError(
            f"IDs de deportistas inexistentes: {faltantes}"
        )

    deportes_incorrectos = []

    for deportista_id, deportista in encontrados.items():
        if not es_atletismo(deportista.get("deporte")):
            deportes_incorrectos.append({
                "id": deportista_id,
                "deporte": deportista.get("deporte"),
            })

    if deportes_incorrectos:
        raise ValueError(
            "Hay deportistas que no pertenecen a atletismo: "
            + json.dumps(
                deportes_incorrectos,
                ensure_ascii=False,
            )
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
        params={
            "on_conflict": "deportista_id,fingerprint",
        },
        headers={
            "Prefer": (
                "resolution=ignore-duplicates,"
                "return=representation"
            ),
        },
        json=registros,
        timeout=TIMEOUT,
    )

    if not respuesta.ok:
        raise RuntimeError(
            f"Error HTTP {respuesta.status_code}: "
            f"{respuesta.text}"
        )

    try:
        contenido = respuesta.json()
    except ValueError:
        raise RuntimeError(
            "Supabase no ha devuelto JSON tras la inserción"
        )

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


def imprimir_resumen_deportistas(registros, insertados_por_id):
    preparados = crear_resumen_por_deportista(registros)

    print("\n========== RESULTADOS POR DEPORTISTA ==========")

    for deportista_id, cantidad in preparados.items():
        insertados = insertados_por_id.get(deportista_id, 0)
        ignorados = cantidad - insertados

        print(
            f"ID {deportista_id}: "
            f"{cantidad} preparados | "
            f"{insertados} insertados | "
            f"{ignorados} ya existentes"
        )

    print("\n========== COMPROBACIÓN NAIARA ==========")

    cantidad = preparados.get(ID_NAIARA, 0)
    insertados = insertados_por_id.get(ID_NAIARA, 0)

    if cantidad:
        print(
            f"NAIARA GARCÍA MORENO (1651): "
            f"{cantidad} resultados preparados, "
            f"{insertados} insertados."
        )
    else:
        print(
            "NAIARA GARCÍA MORENO (1651) NO aparece "
            "en simulacion_carga_tfrrs.json."
        )


def main():
    print("========== CARGA REAL TFRRS ==========")

    simulacion, registros = cargar_simulacion()

    validar_registros(registros)

    print(f"Registros preparados: {len(registros)}")
    print("Simulación validada: apta para carga.")

    if not registros:
        resumen = {
            "registros_preparados": 0,
            "registros_insertados": 0,
            "duplicados_ignorados": 0,
            "deportistas": 0,
            "naiara_1651_incluida": False,
            "tabla": TABLA,
            "sin_borrado_historico": True,
            "estado": "sin_registros_nuevos",
        }

        guardar_informe(resumen)

        print("No había registros nuevos para insertar.")
        print(f"Informe: {SALIDA}")
        return

    url, sesion = conectar()

    deportistas_verificados = comprobar_deportistas(
        url,
        sesion,
        registros,
    )

    payload = [
        preparar_payload(registro)
        for registro in registros
    ]

    insertados = 0
    insertados_por_id = defaultdict(int)

    for inicio in range(0, len(payload), TAMANO_LOTE):
        lote = payload[inicio:inicio + TAMANO_LOTE]

        filas_insertadas = insertar_lote(
            url,
            sesion,
            lote,
        )

        cantidad = len(filas_insertadas)
        insertados += cantidad

        for fila in filas_insertadas:
            deportista_id = int(fila["deportista_id"])
            insertados_por_id[deportista_id] += 1

        numero_lote = inicio // TAMANO_LOTE + 1

        print(
            f"Lote {numero_lote}: "
            f"{cantidad} insertados de {len(lote)} preparados"
        )

    preparados_por_id = crear_resumen_por_deportista(payload)

    imprimir_resumen_deportistas(
        payload,
        insertados_por_id,
    )

    cantidad_naiara = preparados_por_id.get(ID_NAIARA, 0)

    resumen = {
        "registros_preparados": len(payload),
        "registros_insertados": insertados,
        "duplicados_ignorados": len(payload) - insertados,
        "deportistas": len(preparados_por_id),
        "deportistas_verificados": len(deportistas_verificados),
        "naiara_1651_incluida": cantidad_naiara > 0,
        "naiara_1651_preparados": cantidad_naiara,
        "naiara_1651_insertados": insertados_por_id.get(
            ID_NAIARA,
            0,
        ),
        "registros_por_deportista": {
            str(k): v
            for k, v in preparados_por_id.items()
        },
        "insertados_por_deportista": {
            str(k): v
            for k, v in sorted(insertados_por_id.items())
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
