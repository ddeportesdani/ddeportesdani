
"""
Cruce seguro de deportistas de atletismo de Supabase con TFRRS.

- Busca primero en el roster de la universidad correcta.
- Confirma únicamente coincidencias fuertes, únicas y mutuas.
- No asigna un perfil TFRRS a varios deportistas.
- Busca globalmente los deportistas pendientes.
- Las coincidencias de otras universidades quedan como candidatas.
- No modifica Supabase.
- Genera tres informes JSON.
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

UMBRAL_CANDIDATO = 0.80
UMBRAL_CONFIRMACION = 0.90
MARGEN_CONFIRMACION = 0.04


def normalizar_nombre(nombre):
    texto = unicodedata.normalize("NFKD", str(nombre or ""))
    texto = "".join(
        c for c in texto if not unicodedata.combining(c)
    )
    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    return " ".join(texto.split())


def tokens_nombre(nombre):
    return set(normalizar_nombre(nombre).split())


def construir_nombre(deportista):
    return " ".join(
        parte for parte in (
            deportista.get("nombre"),
            deportista.get("apellido"),
        )
        if parte
    ).strip()


def puntuacion_nombre(nombre_a, nombre_b):
    a = tokens_nombre(nombre_a)
    b = tokens_nombre(nombre_b)

    if not a or not b:
        return 0.0

    comunes = a & b

    if len(comunes) < 2:
        return 0.0

    cobertura = len(comunes) / min(len(a), len(b))
    proporcion = len(comunes) / max(len(a), len(b))

    texto_a = " ".join(sorted(a))
    texto_b = " ".join(sorted(b))

    similitud = SequenceMatcher(
        None, texto_a, texto_b
    ).ratio()

    return max(
        cobertura * 0.90 + proporcion * 0.10,
        similitud,
    )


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


def nombre_equipo_equivalente(universidad, equipo):
    esperado = EQUIVALENCIAS.get(universidad)

    if not esperado:
        return False

    return (
        normalizar_nombre(esperado)
        == normalizar_nombre(equipo)
    )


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


def crear_registro(deportista, atleta, equipo, puntuacion, motivo):
    return {
        "id": deportista["id"],
        "nombre": construir_nombre(deportista),
        "universidad": deportista.get("universidad"),
        "nombre_tfrrs": atleta["nombre"],
        "url_perfil": atleta["url"],
        "equipo_tfrrs": equipo["nombre"],
        "division": equipo.get("division"),
        "similitud": round(puntuacion, 3),
        "motivo": motivo,
    }


def ordenar_candidatos(candidatos):
    unicos = {}

    for candidato in candidatos:
        clave = (
            candidato["id"],
            candidato["url_perfil"],
        )

        anterior = unicos.get(clave)

        if (
            anterior is None
            or candidato["similitud"] > anterior["similitud"]
        ):
            unicos[clave] = candidato

    return sorted(
        unicos.values(),
        key=lambda x: (
            -x["similitud"],
            str(x["universidad"] or ""),
            x["nombre"],
        ),
    )


def obtener_mejor_y_segundo(opciones):
    ordenadas = sorted(
        opciones,
        key=lambda x: x["puntuacion"],
        reverse=True,
    )

    mejor = ordenadas[0]

    segundo = (
        ordenadas[1]["puntuacion"]
        if len(ordenadas) > 1
        else 0.0
    )

    return mejor, segundo


def confirmar_coincidencias_mutuas(deportistas, atletas, equipo):
    """
    Confirma únicamente parejas que cumplen:
    - Puntuación mínima de 0.90.
    - El deportista tiene un único mejor perfil.
    - El perfil tiene un único mejor deportista.
    - Hay margen suficiente respecto al segundo candidato.
    """

    opciones_por_deportista = {}
    opciones_por_perfil = {}

    for deportista in deportistas:
        nombre = construir_nombre(deportista)

        for atleta in atletas:
            puntuacion = puntuacion_nombre(
                nombre,
                atleta["nombre"],
            )

            if puntuacion < UMBRAL_CANDIDATO:
                continue

            opcion = {
                "deportista": deportista,
                "atleta": atleta,
                "puntuacion": puntuacion,
            }

            opciones_por_deportista.setdefault(
                deportista["id"], []
            ).append(opcion)

            opciones_por_perfil.setdefault(
                atleta["url"], []
            ).append(opcion)

    confirmadas = []
    candidatos = []

    for opciones in opciones_por_deportista.values():
        for opcion in opciones:
            deportista = opcion["deportista"]
            atleta = opcion["atleta"]
            puntuacion = opcion["puntuacion"]

            mejores_deportista, segundo_deportista = (
                obtener_mejor_y_segundo(
                    opciones_por_deportista[deportista["id"]]
                )
            )

            opciones_perfil = opciones_por_perfil[atleta["url"]]

            mejor_perfil, segundo_perfil = (
                obtener_mejor_y_segundo(opciones_perfil)
            )

            es_mejor_deportista = (
                mejores_deportista["atleta"]["url"] == atleta["url"]
            )

            es_mejor_perfil = (
                mejor_perfil["deportista"]["id"] == deportista["id"]
            )

            margen_deportista = (
                mejores_deportista["puntuacion"] - segundo_deportista
            )

            margen_perfil = (
                mejor_perfil["puntuacion"] - segundo_perfil
            )

            confirmable = (
                es_mejor_deportista
                and es_mejor_perfil
                and puntuacion >= UMBRAL_CONFIRMACION
                and margen_deportista >= MARGEN_CONFIRMACION
                and margen_perfil >= MARGEN_CONFIRMACION
            )

            if confirmable:
                confirmadas.append(opcion)
            else:
                candidatos.append(opcion)

    # Una última protección: un perfil solo puede aparecer
    # una vez entre las coincidencias confirmadas.
    perfiles_usados = set()
    ids_usados = set()
    resultado_seguro = []

    for opcion in sorted(
        confirmadas,
        key=lambda x: x["puntuacion"],
        reverse=True,
    ):
        id_deportista = opcion["deportista"]["id"]
        url_perfil = opcion["atleta"]["url"]

        if id_deportista in ids_usados:
            candidatos.append(opcion)
            continue

        if url_perfil in perfiles_usados:
            candidatos.append(opcion)
            continue

        ids_usados.add(id_deportista)
        perfiles_usados.add(url_perfil)
        resultado_seguro.append(opcion)

    return resultado_seguro, candidatos


def main():
    print("Consultando deportistas de atletismo en Supabase...")
    deportistas = obtener_deportistas(deporte="atletismo")

    print("Consultando directorios TFRRS...")
    equipos = obtener_equipos()

    universidades = sorted({
        (d.get("universidad") or "").strip()
        for d in deportistas
        if d.get("universidad")
    })

    deportistas_por_universidad = {}

    for deportista in deportistas:
        universidad = (deportista.get("universidad") or "").strip()

        if universidad:
            deportistas_por_universidad.setdefault(
                universidad, []
            ).append(deportista)

    coincidencias = []
    candidatos = []
    errores = []

    rosters_consultados = set()
    perfiles_procesados = set()
    urls_confirmadas = set()

    # =====================================================
    # FASE 1: ROSTERS DE LAS UNIVERSIDADES CON EQUIVALENCIA
    # =====================================================

    print("\n========== FASE 1: ROSTERS UNIVERSITARIOS ==========")

    equipos_prioritarios = []

    for universidad in universidades:
        equivalencia = EQUIVALENCIAS.get(universidad)

        if not equivalencia:
            continue

        equipos_prioritarios.extend([
            equipo for equipo in equipos
            if normalizar_nombre(equipo["nombre"])
            == normalizar_nombre(equivalencia)
        ])

    equipos_prioritarios = list({
        equipo["url"]: equipo
        for equipo in equipos_prioritarios
    }.values())

    print(f"Rosters prioritarios: {len(equipos_prioritarios)}")

    for numero, equipo in enumerate(equipos_prioritarios, 1):
        if numero % 20 == 0 or numero == 1:
            print(
                f"Consultando roster {numero}/"
                f"{len(equipos_prioritarios)}: {equipo['nombre']}"
            )

        try:
            atletas = extraer_deportistas_roster(equipo["url"])
            rosters_consultados.add(equipo["url"])

            deportistas_equipo = []

            for universidad in universidades:
                if nombre_equipo_equivalente(
                    universidad,
                    equipo["nombre"],
                ):
                    deportistas_equipo.extend(
                        deportistas_por_universidad.get(
                            universidad, []
                        )
                    )

            confirmadas, posibles = confirmar_coincidencias_mutuas(
                deportistas_equipo,
                atletas,
                equipo,
            )

            for opcion in confirmadas:
                deportista = opcion["deportista"]
                atleta = opcion["atleta"]

                if deportista["id"] in perfiles_procesados:
                    continue

                if atleta["url"] in urls_confirmadas:
                    continue

                coincidencias.append(
                    crear_registro(
                        deportista,
                        atleta,
                        equipo,
                        opcion["puntuacion"],
                        "Coincidencia única y mutua en roster universitario",
                    )
                )

                perfiles_procesados.add(deportista["id"])
                urls_confirmadas.add(atleta["url"])

            for opcion in posibles:
                candidatos.append(
                    crear_registro(
                        opcion["deportista"],
                        opcion["atleta"],
                        equipo,
                        opcion["puntuacion"],
                        "Coincidencia en universidad correcta pendiente de confirmar",
                    )
                )

            time.sleep(0.15)

        except Exception as error:
            errores.append({
                "equipo": equipo["nombre"],
                "url": equipo["url"],
                "error": str(error),
            })

    # =====================================================
    # FASE 2: BÚSQUEDA GLOBAL
    # =====================================================

    pendientes = [
        d for d in deportistas
        if d["id"] not in perfiles_procesados
    ]

    print("\n========== FASE 2: BÚSQUEDA GLOBAL ==========")
    print(f"Deportistas pendientes: {len(pendientes)}")

    equipos_globales = [
        equipo for equipo in equipos
        if equipo["url"] not in rosters_consultados
    ]

    print(f"Equipos TFRRS disponibles: {len(equipos_globales)}")

    for numero, equipo in enumerate(equipos_globales, 1):
        if numero % 50 == 0 or numero == 1:
            print(
                f"Búsqueda global {numero}/"
                f"{len(equipos_globales)}: {equipo['nombre']}"
            )

        try:
            atletas = extraer_deportistas_roster(equipo["url"])
            rosters_consultados.add(equipo["url"])

            for atleta in atletas:
                for deportista in pendientes:
                    puntuacion = puntuacion_nombre(
                        construir_nombre(deportista),
                        atleta["nombre"],
                    )

                    if puntuacion < UMBRAL_CANDIDATO:
                        continue

                    misma_universidad = nombre_equipo_equivalente(
                        deportista.get("universidad"),
                        equipo["nombre"],
                    )

                    if misma_universidad:
                        motivo = (
                            "Coincidencia en equipo esperado "
                            "pendiente de revisión"
                        )
                    else:
                        motivo = (
                            "Coincidencia en otro equipo TFRRS; "
                            "no se asocia automáticamente"
                        )

                    candidatos.append(
                        crear_registro(
                            deportista,
                            atleta,
                            equipo,
                            puntuacion,
                            motivo,
                        )
                    )

            time.sleep(0.10)

        except Exception as error:
            errores.append({
                "equipo": equipo["nombre"],
                "url": equipo["url"],
                "error": str(error),
            })

    # =====================================================
    # GUARDAR INFORMES
    # =====================================================

    coincidencias_unicas = {}
    for registro in coincidencias:
        clave = (registro["id"], registro["url_perfil"])
        coincidencias_unicas[clave] = registro

    datos_coincidencias = list(coincidencias_unicas.values())

    datos_candidatos = ordenar_candidatos(candidatos)

    ids_con_candidato = {
        registro["id"]
        for registro in datos_candidatos
    }

    sin_coincidencia = [
        {
            "id": d["id"],
            "nombre": construir_nombre(d),
            "universidad": d.get("universidad"),
            "division": d.get("division"),
        }
        for d in deportistas
        if (
            d["id"] not in perfiles_procesados
            and d["id"] not in ids_con_candidato
        )
    ]

    guardar_json(
        "coincidencias_tfrrs.json",
        datos_coincidencias,
    )

    guardar_json(
        "candidatos_revision_tfrrs.json",
        datos_candidatos,
    )

    guardar_json(
        "pendientes_tfrrs.json",
        sin_coincidencia,
    )

    # =====================================================
    # RESUMEN
    # =====================================================

    print("\n========== RESUMEN FINAL ==========")
    print(f"ATLETAS EN SUPABASE: {len(deportistas)}")
    print(f"UNIVERSIDADES: {len(universidades)}")
    print(f"EQUIPOS TFRRS CONSULTADOS: {len(rosters_consultados)}")
    print(f"PERFILES TFRRS ASOCIADOS: {len(urls_confirmadas)}")
    print(f"ATLETAS CON COINCIDENCIA: {len(perfiles_procesados)}")
    print(f"CANDIDATOS PARA REVISAR: {len(datos_candidatos)}")
    print(f"SIN CANDIDATOS: {len(sin_coincidencia)}")
    print(f"ROSTERS CON ERROR: {len(errores)}")

    print("\n========== COMPROBACIÓN NAIARA ==========")

    naiara = [
        r for r in datos_coincidencias
        if r["id"] == 1651
    ]

    naiara_candidatos = [
        r for r in datos_candidatos
        if r["id"] == 1651
    ]

    if naiara:
        for registro in naiara:
            print(
                f"NAIARA ASOCIADA: {registro['nombre_tfrrs']} | "
                f"{registro['url_perfil']} | "
                f"{registro['equipo_tfrrs']}"
            )
    elif naiara_candidatos:
        for registro in naiara_candidatos:
            print(
                f"NAIARA PENDIENTE: {registro['nombre_tfrrs']} | "
                f"{registro['equipo_tfrrs']}"
            )
    else:
        print("Naiara sigue sin coincidencia en este cruce.")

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
