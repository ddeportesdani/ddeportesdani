
"""
Cruza los deportistas de Supabase con los rosters de TFRRS.

- No modifica Supabase.
- Mantiene las coincidencias exactas para el descargador.
- Busca también coincidencias exactas en otros equipos TFRRS.
- Detecta posibles variantes de nombres.
- No incorpora coincidencias dudosas automáticamente.
- Guarda candidatos pendientes en otro JSON.
"""

import json
import re
import time
import unicodedata
from pathlib import Path
from difflib import SequenceMatcher

from conectores.supabase import obtener_deportistas
from conectores.tfrrs import descargar_pagina_tfrrs
from inspeccionar_tfrrs import EQUIVALENCIAS, obtener_equipos


CARPETA = Path(__file__).resolve().parent


def normalizar_nombre(nombre):
    texto = unicodedata.normalize("NFKD", str(nombre or ""))
    texto = "".join(
        c for c in texto if not unicodedata.combining(c)
    )
    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)

    # Eliminar espacios repetidos.
    return " ".join(texto.split())


def clave_nombre(nombre):
    """
    Ignora el orden de las palabras.
    Ejemplo: Angel Galan = Galan Angel.
    """
    return tuple(sorted(normalizar_nombre(nombre).split()))


def similitud_nombres(nombre_a, nombre_b):
    """
    Calcula similitud entre nombres normalizados.
    """
    a = " ".join(clave_nombre(nombre_a))
    b = " ".join(clave_nombre(nombre_b))

    if not a or not b:
        return 0

    return SequenceMatcher(None, a, b).ratio()


def nombres_equivalentes(nombre_a, nombre_b):
    """
    Coincidencia exacta o por palabras completas.
    """
    a = clave_nombre(nombre_a)
    b = clave_nombre(nombre_b)

    if not a or not b:
        return False

    if a == b:
        return True

    # Admite que uno de los nombres omita un segundo nombre,
    # pero exige al menos dos palabras coincidentes.
    comunes = set(a) & set(b)

    if len(comunes) >= 2:
        proporcion = len(comunes) / max(len(set(a)), len(set(b)))

        if proporcion >= 0.80:
            return True

    return False


def construir_nombre(deportista):
    return " ".join(
        parte for parte in (
            deportista.get("nombre"),
            deportista.get("apellido"),
        )
        if parte
    ).strip()


def extraer_deportistas_roster(url):
    pagina = descargar_pagina_tfrrs(url)
    encontrados = {}

    for enlace in pagina["soup"].select('a[href*="/athletes/"]'):
        nombre = enlace.get_text(" ", strip=True)

        if not nombre:
            nombre = enlace.get("title", "").strip()

        href = enlace.get("href", "").strip()

        if not nombre or not href:
            continue

        if href.startswith("/"):
            href = "https://www.tfrrs.org" + href

        if not href.startswith("https://www.tfrrs.org/athletes/"):
            continue

        encontrados[href] = {
            "nombre": nombre,
            "url": href,
        }

    return list(encontrados.values())


def guardar_json(nombre, datos):
    archivo = CARPETA / nombre

    with open(archivo, "w", encoding="utf-8") as salida:
        json.dump(
            datos,
            salida,
            ensure_ascii=False,
            indent=2,
        )

    print(f"Archivo generado: {archivo}")
    return archivo


def nombre_equipo_equivalente(universidad, equipo):
    esperado = EQUIVALENCIAS.get(universidad)

    if not esperado:
        return False

    return (
        normalizar_nombre(esperado)
        == normalizar_nombre(equipo)
    )


def main():
    print("Consultando deportistas de atletismo en Supabase...")
    deportistas = obtener_deportistas(deporte="atletismo")

    print("Consultando directorios TFRRS...")
    equipos = obtener_equipos()

    universidades = sorted({
        d.get("universidad", "").strip()
        for d in deportistas
        if d.get("universidad")
    })

    # Índice de deportistas.
    indice = {}

    for deportista in deportistas:
        nombre = construir_nombre(deportista)

        if not nombre:
            continue

        clave = clave_nombre(nombre)

        indice.setdefault(clave, []).append({
            "id": deportista["id"],
            "nombre": nombre,
            "universidad": deportista.get("universidad"),
        })

    # Índice de equipos por universidad.
    equipos_por_universidad = {}

    for universidad in universidades:
        equivalencia = EQUIVALENCIAS.get(universidad)

        if not equivalencia:
            continue

        equipos_por_universidad[universidad] = [
            equipo for equipo in equipos
            if normalizar_nombre(equipo["nombre"])
            == normalizar_nombre(equivalencia)
        ]

    coincidencias = {}
    candidatos = []

    rosters_consultados = set()
    atletas_encontrados = set()
    errores = []

    def registrar_coincidencia(deportista, atleta, equipo):
        registro = {
            **deportista,
            "nombre_tfrrs": atleta["nombre"],
            "url_perfil": atleta["url"],
            "equipo_tfrrs": equipo["nombre"],
            "division": equipo["division"],
        }

        coincidencias.setdefault(
            deportista["id"], []
        ).append(registro)

        atletas_encontrados.add(deportista["id"])

    def consultar_roster(equipo, universidad_origen=None):
        url = equipo["url"]

        if url in rosters_consultados:
            return

        rosters_consultados.add(url)

        try:
            atletas_roster = extraer_deportistas_roster(url)

            for atleta in atletas_roster:
                nombre_tfrrs = atleta["nombre"]
                clave = clave_nombre(nombre_tfrrs)

                # Primera pasada: coincidencia exacta.
                if clave in indice:
                    for deportista in indice[clave]:
                        universidad = deportista["universidad"]

                        if nombre_equipo_equivalente(
                            universidad,
                            equipo["nombre"],
                        ):
                            registrar_coincidencia(
                                deportista,
                                atleta,
                                equipo,
                            )
                        else:
                            candidatos.append({
                                **deportista,
                                "nombre_tfrrs": nombre_tfrrs,
                                "url_perfil": atleta["url"],
                                "equipo_tfrrs": equipo["nombre"],
                                "division": equipo["division"],
                                "motivo": "Nombre exacto, universidad diferente",
                                "similitud": 1.0,
                            })

                    continue

                # Segunda pasada: posibles variantes de nombre.
                for deportista in deportistas:
                    nombre_supabase = construir_nombre(deportista)

                    if not nombre_supabase:
                        continue

                    universidad = deportista.get("universidad")

                    # Solo buscar variantes dentro del equipo esperado.
                    if not nombre_equipo_equivalente(
                        universidad,
                        equipo["nombre"],
                    ):
                        continue

                    puntuacion = similitud_nombres(
                        nombre_supabase,
                        nombre_tfrrs,
                    )

                    if puntuacion >= 0.82:
                        candidatos.append({
                            "id": deportista["id"],
                            "nombre": nombre_supabase,
                            "universidad": universidad,
                            "nombre_tfrrs": nombre_tfrrs,
                            "url_perfil": atleta["url"],
                            "equipo_tfrrs": equipo["nombre"],
                            "division": equipo["division"],
                            "motivo": "Posible variante de nombre",
                            "similitud": round(puntuacion, 3),
                        })

            return

        except Exception as error:
            errores.append({
                "equipo": equipo["nombre"],
                "url": url,
                "error": str(error),
            })

    # =====================================================
    # FASE 1: ROSTERS DE LAS UNIVERSIDADES CONOCIDAS
    # =====================================================

    print("\n========== FASE 1: ROSTERS UNIVERSITARIOS ==========")

    equipos_prioritarios = []

    for universidad in universidades:
        equipos_prioritarios.extend(
            equipos_por_universidad.get(universidad, [])
        )

    # Eliminar equipos repetidos.
    equipos_prioritarios = list({
        equipo["url"]: equipo
        for equipo in equipos_prioritarios
    }.values())

    for numero, equipo in enumerate(equipos_prioritarios, 1):
        if numero % 20 == 0 or numero == 1:
            print(
                f"Consultando roster {numero}/"
                f"{len(equipos_prioritarios)}: "
                f"{equipo['nombre']}"
            )

        consultar_roster(equipo)
        time.sleep(0.15)

    # =====================================================
    # FASE 2: BÚSQUEDA GLOBAL DE LOS QUE SIGUEN SIN PERFIL
    # =====================================================

    pendientes = [
        d for d in deportistas
        if d["id"] not in atletas_encontrados
    ]

    print("\n========== FASE 2: BÚSQUEDA GLOBAL ==========")
    print(f"Deportistas pendientes: {len(pendientes)}")
    print(f"Equipos TFRRS disponibles: {len(equipos)}")

    # Solo se buscan coincidencias exactas en otros equipos.
    # No se asocian automáticamente a otra universidad.
    nombres_pendientes = {}

    for deportista in pendientes:
        clave = clave_nombre(construir_nombre(deportista))

        if clave:
            nombres_pendientes.setdefault(
                clave, []
            ).append(deportista)

    equipos_globales = [
        equipo for equipo in equipos
        if equipo["url"] not in rosters_consultados
    ]

    for numero, equipo in enumerate(equipos_globales, 1):
        if numero % 50 == 0 or numero == 1:
            print(
                f"Búsqueda global {numero}/"
                f"{len(equipos_globales)}: "
                f"{equipo['nombre']}"
            )

        try:
            atletas_roster = extraer_deportistas_roster(
                equipo["url"]
            )

            rosters_consultados.add(equipo["url"])

            for atleta in atletas_roster:
                clave = clave_nombre(atleta["nombre"])

                if clave not in nombres_pendientes:
                    continue

                for deportista in nombres_pendientes[clave]:
                    candidatos.append({
                        "id": deportista["id"],
                        "nombre": construir_nombre(deportista),
                        "universidad": deportista.get("universidad"),
                        "nombre_tfrrs": atleta["nombre"],
                        "url_perfil": atleta["url"],
                        "equipo_tfrrs": equipo["nombre"],
                        "division": equipo["division"],
                        "motivo": "Coincidencia exacta en otro equipo TFRRS",
                        "similitud": 1.0,
                    })

            time.sleep(0.10)

        except Exception as error:
            errores.append({
                "equipo": equipo["nombre"],
                "url": equipo["url"],
                "error": str(error),
            })

    # =====================================================
    # GUARDAR RESULTADOS
    # =====================================================

    registros = {}

    for resultados in coincidencias.values():
        for resultado in resultados:
            clave = (
                resultado["id"],
                resultado["url_perfil"],
            )
            registros[clave] = resultado

    datos_coincidencias = list(registros.values())

    guardar_json(
        "coincidencias_tfrrs.json",
        datos_coincidencias,
    )

    # Eliminar candidatos duplicados.
    candidatos_unicos = {}

    for candidato in candidatos:
        clave = (
            candidato["id"],
            candidato["url_perfil"],
        )

        anterior = candidatos_unicos.get(clave)

        if (
            anterior is None
            or candidato["similitud"] > anterior["similitud"]
        ):
            candidatos_unicos[clave] = candidato

    datos_candidatos = sorted(
        candidatos_unicos.values(),
        key=lambda x: (
            -x["similitud"],
            x["universidad"] or "",
            x["nombre"],
        ),
    )

    guardar_json(
        "candidatos_revision_tfrrs.json",
        datos_candidatos,
    )

    # =====================================================
    # RESUMEN
    # =====================================================

    encontrados = set(coincidencias)

    perfiles_unicos = {
        registro["url_perfil"]
        for registro in datos_coincidencias
    }

    print("\n========== RESUMEN FINAL ==========")
    print(f"ATLETAS EN SUPABASE: {len(deportistas)}")
    print(f"UNIVERSIDADES: {len(universidades)}")
    print(f"EQUIPOS TFRRS CONSULTADOS: {len(rosters_consultados)}")
    print(f"PERFILES TFRRS ASOCIADOS: {len(perfiles_unicos)}")
    print(f"ATLETAS CON COINCIDENCIA: {len(encontrados)}")
    print(
        "ATLETAS SIN COINCIDENCIA CONFIRMADA: "
        f"{len(deportistas) - len(encontrados)}"
    )
    print(f"CANDIDATOS PARA REVISAR: {len(datos_candidatos)}")
    print(f"ROSTERS CON ERROR: {len(errores)}")

    print("\n========== CANDIDATOS MÁS PROMETEDORES ==========")

    for candidato in datos_candidatos[:30]:
        print(
            f"ID {candidato['id']} | "
            f"{candidato['nombre']} -> "
            f"{candidato['nombre_tfrrs']} | "
            f"{candidato['universidad']} | "
            f"{candidato['equipo_tfrrs']} | "
            f"{candidato['similitud']}"
        )

    if errores:
        print("\n========== ERRORES ==========")

        for error in errores:
            print(
                f"{error['equipo']} | "
                f"{error['url']} | "
                f"{error['error']}"
            )

    print("\nProceso terminado. No se ha escrito nada en Supabase.")


if __name__ == "__main__":
    main()
