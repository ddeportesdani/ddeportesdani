"""
Simulación de carga masiva TFRRS en Supabase.

Solo lectura. Exige una extracción no vacía y una validación previa apta.
Comprueba asociaciones, deportistas y fingerprints actuales/anteriores.
No inserta, actualiza ni elimina registros.
"""

import hashlib
import json
import os
from pathlib import Path

import requests

from conectores.atletismo import normalizar_resultado

DIRECTORIO = Path(__file__).resolve().parent
ARCHIVO_ENTRADA = DIRECTORIO / "resultados_tfrrs_simulacion.json"
ARCHIVO_VALIDACION = DIRECTORIO / "validacion_resultados_tfrrs.json"
ARCHIVO_SALIDA = DIRECTORIO / "simulacion_carga_tfrrs.json"

TABLA = "estadisticas_historial"
TABLA_DEP = "deportistas"
TAMANO_PAGINA = 1000
TAMANO_LOTE = 100
TIMEOUT = 30
IDS_EXCLUIDOS_REVISION = {839, 767, 13}


def leer_json(ruta):
    if not ruta.exists():
        raise FileNotFoundError(f"No existe el archivo: {ruta}")
    with ruta.open(encoding="utf-8") as archivo:
        return json.load(archivo)


def cargar_y_comprobar_informes():
    informe = leer_json(ARCHIVO_ENTRADA)
    validacion = leer_json(ARCHIVO_VALIDACION)

    if not isinstance(informe, dict) or not isinstance(validacion, dict):
        raise ValueError("Los informes de extracción/validación no son objetos JSON")

    if validacion.get("apto_para_carga") is not True:
        raise ValueError("La validación previa no está marcada como apta")

    perfiles = informe.get("perfiles")
    if not isinstance(perfiles, list) or not perfiles:
        raise ValueError("No hay perfiles extraídos; se cancela la simulación")

    total_resultados = sum(
        len(p.get("resultados", []))
        for p in perfiles
        if isinstance(p, dict) and isinstance(p.get("resultados", []), list)
    )
    if total_resultados <= 0:
        raise ValueError("La extracción contiene cero resultados")

    if validacion.get("perfiles_analizados") != len(perfiles):
        raise ValueError("La validación no corresponde al informe de extracción")

    if validacion.get("resultados_analizados") != total_resultados:
        raise ValueError("El número de resultados validados no coincide con la extracción")

    if informe.get("perfiles_con_error", 0) != 0:
        raise ValueError("Hay perfiles con error en la descarga")

    return informe, validacion


def crear_sesion():
    url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    clave = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not url or not clave:
        raise RuntimeError("Faltan SUPABASE_URL o SUPABASE_SERVICE_ROLE_KEY")

    sesion = requests.Session()
    sesion.headers.update({
        "apikey": clave,
        "Authorization": f"Bearer {clave}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    })
    return url, sesion


def obtener_deportistas_supabase(url, sesion, ids):
    deportistas = {}
    ids = sorted(set(ids))

    for inicio in range(0, len(ids), TAMANO_LOTE):
        lote = ids[inicio:inicio + TAMANO_LOTE]
        respuesta = sesion.get(
            f"{url}/rest/v1/{TABLA_DEP}",
            params={
                "select": "id,nombre,apellido,universidad,deporte",
                "id": f"in.({','.join(map(str, lote))})",
            },
            timeout=TIMEOUT,
        )
        respuesta.raise_for_status()
        filas = respuesta.json()
        if not isinstance(filas, list):
            raise ValueError("Formato inesperado al consultar deportistas")
        for fila in filas:
            deportistas[int(fila["id"])] = fila
    return deportistas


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
        if not isinstance(filas, list):
            raise ValueError("Formato inesperado al consultar historial")

        for fila in filas:
            if fila.get("fingerprint"):
                fingerprints.add(fila["fingerprint"])

        if len(filas) < TAMANO_PAGINA:
            break
        inicio += TAMANO_PAGINA

    return fingerprints


def fingerprint_anterior(resultado):
    """Reproduce la huella anterior, que no incorporaba la ronda."""
    campos = [
        resultado["deporte_clave"],
        resultado["modalidad"],
        resultado["temporada"],
        resultado.get("fecha"),
        resultado.get("competicion"),
        resultado.get("prueba"),
        resultado.get("marca"),
        resultado.get("puesto"),
    ]
    contenido = json.dumps(
        campos, ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(contenido.encode("utf-8")).hexdigest()


def es_atletismo(deporte):
    texto = str(deporte or "").strip().lower()
    return (
        "atlet" in texto
        or "track" in texto
        or "field" in texto
        or "cross country" in texto
    )


def preparar_registros(informe, deportistas_supabase):
    preparados = []
    errores = []
    perfiles_por_deportista = {}
    urls_vistas = set()

    for perfil in informe.get("perfiles", []):
        url_perfil = perfil.get("url_perfil")
        asociados = perfil.get("deportistas", [])

        if not url_perfil:
            errores.append({"tipo": "perfil_sin_url"})
            continue

        if url_perfil in urls_vistas:
            errores.append({"tipo": "url_perfil_repetida", "url": url_perfil})
            continue
        urls_vistas.add(url_perfil)

        if len(asociados) != 1:
            errores.append({
                "tipo": "perfil_no_individual",
                "url": url_perfil,
                "numero_deportistas": len(asociados),
            })
            continue

        try:
            deportista_id = int(asociados[0].get("id"))
        except (TypeError, ValueError):
            errores.append({
                "tipo": "identificador_invalido",
                "url": url_perfil,
            })
            continue

        if deportista_id in IDS_EXCLUIDOS_REVISION:
            errores.append({
                "tipo": "deportista_excluido_encontrado",
                "deportista_id": deportista_id,
            })
            continue

        perfiles_por_deportista.setdefault(deportista_id, []).append(perfil)

    ids_con_varios_perfiles = {
        identificador
        for identificador, lista in perfiles_por_deportista.items()
        if len(lista) > 1
    }
    for identificador in sorted(ids_con_varios_perfiles):
        errores.append({
            "tipo": "deportista_con_varios_perfiles",
            "deportista_id": identificador,
            "numero_perfiles": len(perfiles_por_deportista[identificador]),
        })

    for deportista_id, lista_perfiles in perfiles_por_deportista.items():
        if deportista_id in ids_con_varios_perfiles:
            continue

        deportista_db = deportistas_supabase.get(deportista_id)
        if not deportista_db:
            errores.append({
                "tipo": "deportista_no_existe_en_supabase",
                "deportista_id": deportista_id,
            })
            continue

        if not es_atletismo(deportista_db.get("deporte")):
            errores.append({
                "tipo": "deporte_no_es_atletismo",
                "deportista_id": deportista_id,
                "deporte": deportista_db.get("deporte"),
            })
            continue

        perfil = lista_perfiles[0]
        url_perfil = perfil["url_perfil"]
        deportista = perfil["deportistas"][0]

        for resultado in perfil.get("resultados", []):
            datos = dict(resultado)
            datos["fuente"] = datos.get("fuente") or "TFRRS"
            datos["url_fuente"] = datos.get("url_fuente") or url_perfil
            datos["nombre_deportista"] = (
                datos.get("nombre_deportista")
                or deportista.get("nombre")
                or (
                    f"{deportista_db.get('nombre', '')} "
                    f"{deportista_db.get('apellido', '')}"
                ).strip()
            )

            try:
                normalizado = normalizar_resultado(datos)
                normalizado["deportista_id"] = deportista_id
                preparados.append(normalizado)
            except (ValueError, TypeError, KeyError) as error:
                errores.append({
                    "tipo": "resultado_rechazado",
                    "deportista_id": deportista_id,
                    "competicion": resultado.get("competicion"),
                    "prueba": resultado.get("prueba"),
                    "error": str(error),
                })

    return preparados, errores


def simular(url, sesion, preparados):
    ids = sorted({registro["deportista_id"] for registro in preparados})
    existentes_por_id = {}

    for numero, deportista_id in enumerate(ids, start=1):
        print(
            f"Consultando historial {numero}/{len(ids)} "
            f"(ID {deportista_id})"
        )
        existentes_por_id[deportista_id] = obtener_fingerprints(
            url, sesion, deportista_id
        )

    nuevos, existentes, duplicados = [], [], []
    vistos = set()

    for registro in preparados:
        deportista_id = registro["deportista_id"]
        clave = (deportista_id, registro["fingerprint"])

        if clave in vistos:
            duplicados.append(registro)
            continue
        vistos.add(clave)

        historicos = existentes_por_id[deportista_id]
        huellas_compatibles = {
            registro["fingerprint"],
            fingerprint_anterior(registro),
        }

        if huellas_compatibles.intersection(historicos):
            existentes.append(registro)
        else:
            nuevos.append(registro)

    return nuevos, existentes, duplicados


def main():
    print("========== SIMULACIÓN DE CARGA TFRRS ==========")
    informe, validacion = cargar_y_comprobar_informes()

    ids = []
    for perfil in informe["perfiles"]:
        asociados = perfil.get("deportistas", [])
        if len(asociados) == 1:
            try:
                ids.append(int(asociados[0].get("id")))
            except (TypeError, ValueError):
                pass

    if not ids:
        raise ValueError("No hay IDs de deportistas para verificar")

    url, sesion = crear_sesion()
    print("Conexión REST preparada. Solo lectura.")
    deportistas_supabase = obtener_deportistas_supabase(url, sesion, ids)

    preparados, errores = preparar_registros(informe, deportistas_supabase)
    print(f"Resultados preparados: {len(preparados)}")
    print(f"Incidencias: {len(errores)}")

    if not preparados:
        raise SystemExit("Cero resultados preparados. Se cancela la carga.")

    nuevos, existentes, duplicados = simular(url, sesion, preparados)

    apto = (
        validacion.get("apto_para_carga") is True
        and len(preparados) > 0
        and len(errores) == 0
        and len(duplicados) == 0
    )

    resumen = {
        "modo": "simulacion_sin_escritura",
        "validacion_previa_apta": True,
        "apto_para_carga": apto,
        "perfiles_analizados": len(informe["perfiles"]),
        "resultados_preparados": len(preparados),
        "registros_nuevos": len(nuevos),
        "registros_ya_existentes": len(existentes),
        "duplicados_en_lote": len(duplicados),
        "registros_rechazados": len(errores),
        "deportistas": len({r["deportista_id"] for r in preparados}),
        "nuevos": nuevos,
        "existentes": existentes,
        "duplicados": duplicados,
        "errores": errores,
    }

    with ARCHIVO_SALIDA.open("w", encoding="utf-8") as archivo:
        json.dump(resumen, archivo, ensure_ascii=False, indent=2)

    print("\n========== RESUMEN ==========")
    print(f"Resultados preparados: {len(preparados)}")
    print(f"Registros nuevos: {len(nuevos)}")
    print(f"Ya existentes: {len(existentes)}")
    print(f"Duplicados en el lote: {len(duplicados)}")
    print(f"Incidencias: {len(errores)}")
    print(f"Deportistas asociados: {resumen['deportistas']}")
    print("APTO PARA CARGA:", "SÍ" if apto else "NO")
    print(f"Informe: {ARCHIVO_SALIDA}")
    print("SIMULACIÓN TERMINADA. NO SE HA ESCRITO EN SUPABASE.")

    if not apto:
        raise SystemExit("Simulación no apta. Se bloquea la carga.")


if __name__ == "__main__":
    main()
