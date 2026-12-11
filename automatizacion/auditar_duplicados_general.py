
"""
Auditoría general de posibles duplicados en Supabase.

SOLO LECTURA:
- No inserta, actualiza ni elimina registros.
- Consulta deportistas por páginas.
- Compara nombre, universidad, deporte y sexo.
- Detecta coincidencias entre universidades que podrían ser traslados.
- Señala diferencias de temporada y de información del perfil.
- Genera auditoria_duplicados_general.json.
"""

import json
import os
import re
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import requests


CARPETA = Path(__file__).resolve().parent
ARCHIVO_SALIDA = CARPETA / "auditoria_duplicados_general.json"

TAMANO_PAGINA = 500
TIMEOUT = 40

COLUMNAS = (
    "id,nombre,apellido,deporte,universidad,division,"
    "temporada,sexo,foto_url,foto_competicion_url,"
    "biografia,estadisticas,calendario"
)


def normalizar(valor):
    texto = unicodedata.normalize("NFKD", str(valor or ""))
    texto = "".join(
        caracter
        for caracter in texto
        if not unicodedata.combining(caracter)
    )
    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    return " ".join(texto.split())


def nombre_completo(deportista):
    return " ".join(
        parte.strip()
        for parte in (
            str(deportista.get("nombre") or ""),
            str(deportista.get("apellido") or ""),
        )
        if parte and parte.strip()
    ).strip()


def valor_no_vacio(valor):
    if valor is None:
        return False

    if isinstance(valor, str):
        return bool(valor.strip())

    if isinstance(valor, (dict, list)):
        return len(valor) > 0

    return True


def puntuacion_completitud(deportista):
    campos = (
        "foto_url",
        "foto_competicion_url",
        "biografia",
        "estadisticas",
        "calendario",
    )

    return sum(
        1
        for campo in campos
        if valor_no_vacio(deportista.get(campo))
    )


def consultar_deportistas():
    url = os.environ["SUPABASE_URL"].rstrip("/")
    clave = os.environ["SUPABASE_SERVICE_ROLE_KEY"]

    endpoint = f"{url}/rest/v1/deportistas"

    cabeceras = {
        "apikey": clave,
        "Authorization": f"Bearer {clave}",
        "Accept": "application/json",
    }

    registros = []
    inicio = 0

    print("Consultando deportistas en Supabase...")

    while True:
        fin = inicio + TAMANO_PAGINA - 1

        respuesta = requests.get(
            endpoint,
            headers={
                **cabeceras,
                "Range": f"{inicio}-{fin}",
            },
            params={
                "select": COLUMNAS,
                "order": "id.asc",
            },
            timeout=TIMEOUT,
        )

        respuesta.raise_for_status()
        pagina = respuesta.json()

        if not isinstance(pagina, list):
            raise ValueError(
                "Supabase no ha devuelto una lista de deportistas."
            )

        registros.extend(pagina)

        print(
            f"Registros consultados: {len(registros)}"
        )

        if len(pagina) < TAMANO_PAGINA:
            break

        inicio += TAMANO_PAGINA

    return registros


def preparar_registro(deportista):
    nombre = nombre_completo(deportista)

    return {
        "id": deportista.get("id"),
        "nombre": nombre,
        "universidad": deportista.get("universidad"),
        "deporte": deportista.get("deporte"),
        "division": deportista.get("division"),
        "temporada": deportista.get("temporada"),
        "sexo": deportista.get("sexo"),
        "completitud": puntuacion_completitud(deportista),
        "_nombre": normalizar(nombre),
        "_universidad": normalizar(deportista.get("universidad")),
        "_deporte": normalizar(deportista.get("deporte")),
    }


def diferencia_ids_159(registros):
    ids = []

    for registro in registros:
        try:
            ids.append(int(registro["id"]))
        except (TypeError, ValueError, KeyError):
            continue

    ids = sorted(set(ids))

    return any(
        abs(ids[i] - ids[j]) == 159
        for i in range(len(ids))
        for j in range(i + 1, len(ids))
    )


def resumir_grupo(registros, tipo):
    temporadas = sorted({
        str(r["temporada"]).strip()
        for r in registros
        if r.get("temporada") is not None
        and str(r["temporada"]).strip()
    })

    sexos = sorted({
        normalizar(r.get("sexo"))
        for r in registros
        if normalizar(r.get("sexo"))
    })

    universidades = sorted({
        r.get("universidad") or "(sin universidad)"
        for r in registros
    })

    return {
        "tipo": tipo,
        "numero_registros": len(registros),
        "nombres": sorted({
            r["nombre"] for r in registros if r["nombre"]
        }),
        "universidades": universidades,
        "deportes": sorted({
            r.get("deporte") or "(sin deporte)"
            for r in registros
        }),
        "sexos_detectados": sexos,
        "hay_conflicto_sexo": len(sexos) > 1,
        "temporadas": temporadas,
        "hay_temporadas_distintas": len(temporadas) > 1,
        "hay_temporada_vacia": any(
            not r.get("temporada") for r in registros
        ),
        "ids_separados_159": diferencia_ids_159(registros),
        "registros": registros,
        "recomendacion": (
            "Revisar identidad y datos asociados antes de consolidar. "
            "No borrar automáticamente."
        ),
    }


def auditar(registros_originales):
    registros = [
        preparar_registro(registro)
        for registro in registros_originales
    ]

    por_nombre_universidad_deporte = defaultdict(list)
    por_nombre_deporte = defaultdict(list)

    for registro in registros:
        nombre = registro["_nombre"]
        deporte = registro["_deporte"]
        universidad = registro["_universidad"]

        if not nombre:
            continue

        por_nombre_deporte[(nombre, deporte)].append(registro)

        if universidad:
            clave = (nombre, universidad, deporte)
            por_nombre_universidad_deporte[clave].append(registro)

    posibles_misma_universidad = []
    coincidencias_varias_universidades = []

    for grupo in por_nombre_universidad_deporte.values():
        if len(grupo) < 2:
            continue

        sexos = {
            normalizar(r.get("sexo"))
            for r in grupo
            if normalizar(r.get("sexo"))
        }

        if len(sexos) > 1:
            tipo = "revisar_conflicto_de_sexo"
        else:
            tipo = "posible_duplicado_misma_universidad"

        posibles_misma_universidad.append(
            resumir_grupo(grupo, tipo)
        )

    for grupo in por_nombre_deporte.values():
        if len(grupo) < 2:
            continue

        universidades = {
            r["_universidad"]
            for r in grupo
            if r["_universidad"]
        }

        if len(universidades) < 2:
            continue

        coincidencias_varias_universidades.append(
            resumir_grupo(
                grupo,
                "mismo_nombre_en_varias_universidades",
            )
        )

    posibles_misma_universidad.sort(
        key=lambda x: (
            x["tipo"],
            x["universidades"],
            x["nombres"],
        )
    )

    coincidencias_varias_universidades.sort(
        key=lambda x: (
            x["nombres"],
            x["deportes"],
        )
    )

    grupos_con_id_159 = [
        grupo
        for grupo in posibles_misma_universidad
        if grupo["ids_separados_159"]
    ]

    resumen = {
        "fecha_auditoria": datetime.now(
            timezone.utc
        ).isoformat(),
        "modo": "solo_lectura",
        "escritura_supabase": False,
        "total_deportistas": len(registros),
        "grupos_misma_universidad": len(
            posibles_misma_universidad
        ),
        "grupos_con_conflicto_sexo": sum(
            1
            for grupo in posibles_misma_universidad
            if grupo["hay_conflicto_sexo"]
        ),
        "grupos_en_varias_universidades": len(
            coincidencias_varias_universidades
        ),
        "grupos_con_ids_separados_159": len(
            grupos_con_id_159
        ),
        "registros_en_grupos_misma_universidad": sum(
            grupo["numero_registros"]
            for grupo in posibles_misma_universidad
        ),
    }

    return {
        "resumen": resumen,
        "posibles_duplicados_misma_universidad":
            posibles_misma_universidad,
        "mismos_nombres_varias_universidades":
            coincidencias_varias_universidades,
    }


def main():
    deportistas = consultar_deportistas()

    if not deportistas:
        raise RuntimeError(
            "Supabase no ha devuelto deportistas. "
            "Se cancela la auditoría."
        )

    informe = auditar(deportistas)

    with open(
        ARCHIVO_SALIDA,
        "w",
        encoding="utf-8",
    ) as archivo:
        json.dump(
            informe,
            archivo,
            ensure_ascii=False,
            indent=2,
        )

    print("\n========== AUDITORÍA TERMINADA ==========")
    print(
        json.dumps(
            informe["resumen"],
            ensure_ascii=False,
            indent=2,
        )
    )
    print(f"\nInforme generado: {ARCHIVO_SALIDA}")
    print("Supabase: solo lectura. No se ha modificado nada.")


if __name__ == "__main__":
    main()
