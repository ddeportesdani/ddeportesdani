
"""
Cruza todos los deportistas de atletismo de Supabase con TFRRS.

- Reconoce nombres con apellidos adicionales.
- Busca primero en el equipo universitario correcto.
- Solo confirma automáticamente coincidencias fiables.
- Busca globalmente los perfiles que sigan pendientes.
- No modifica Supabase.
- Genera coincidencias, candidatos y deportistas pendientes.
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
    return " ".join(texto.split())


def tokens_nombre(nombre):
    return set(normalizar_nombre(nombre).split())


def clave_nombre(nombre):
    return tuple(sorted(tokens_nombre(nombre)))


def construir_nombre(deportista):
    return " ".join(
        parte for parte in (
            deportista.get("nombre"),
            deportista.get("apellido"),
        )
        if parte
    ).strip()


def puntuacion_nombre(nombre_a, nombre_b):
    """
    Compara nombres ignorando orden, tildes y apellidos adicionales.
    Naiara Garcia = Naiara Garcia Moreno.
    """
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


def nombres_equivalentes(nombre_a, nombre_b):
    return puntuacion_nombre(nombre_a, nombre_b) >= 0.80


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
        "division": equipo["division"],
        "similitud": round(puntuacion, 3),
        "motivo": motivo,
    }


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

    deportistas_por_universidad = {}

    for deportista in deportistas:
        universidad = (deportista.get("universidad") or "").strip()

        if universidad:
            deportistas_por_universidad.setdefault(
                universidad, []
            ).append(deportista)

    coincidencias = {}
    candidatos = []
    errores = []

    rosters_consultados = set()
    perfiles_procesados = set()

    def registrar_coincidencia(deportista, atleta, equipo, puntuacion, motivo):
        registro = crear_registro(
            deportista,
            atleta,
            equipo,
            puntuacion,
            motivo,
        )

        coincidencias.setdefault(
            deportista["id"], []
        ).append(registro)

        perfiles_procesados.add(deportista["id"])

    def registrar_candidato(deportista, atleta, equipo, puntuacion, motivo):
        candidatos.append(
            crear_registro(
                deportista,
                atleta,
                equipo,
                puntuacion,
                motivo,
            )
        )

    def consultar_roster(equipo):
        url = equipo["url"]

        if url in rosters_consultados:
            return

        rosters_consultados.add(url)

        try:
            atletas_roster = extraer_deportistas_roster(url)

            # Solo candidatos de la universidad que corresponde
            # al equipo consultado.
            universidades_equipo = [
                universidad
                for universidad in universidades
                if nombre_equipo_equivalente(
                    universidad,
                    equipo["nombre"],
                )
            ]

            deportistas_equipo = []

            for universidad in universidades_equipo:
                deportistas_equipo.extend(
                    deportistas_por_universidad.get(universidad, [])
                )

            for atleta in atletas_roster:
                posibles = []

                for deportista in deportistas_equipo:
                    puntuacion = puntuacion_nombre(
                        construir_nombre(deportista),
                        atleta["nombre"],
                    )

                    if puntuacion >= 0.80:
                        posibles.append((deportista, puntuacion))

                # No asociar si el nombre es ambiguo.
                if len(posibles) == 1:
                    deportista, puntuacion = posibles[0]

                    registrar_coincidencia(
                        deportista,
                        atleta,
                        equipo,
                        puntuacion,
                        "Coincidencia fiable en roster universitario",
                    )

                elif len(posibles) > 1:
                    for deportista, puntuacion in posibles:
                        registrar_candidato(
                            deportista,
                            atleta,
                            equipo,
                            puntuacion,
                            "Nombre coincidente con varios deportistas",
                        )

        except Exception as error:
            errores.append({
                "equipo": equipo["nombre"],
                "url": url,
                "error": str(error),
            })

    # =====================================================
    # FASE 1: ROSTERS UNIVERSITARIOS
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

        consultar_roster(equipo)
        time.sleep(0.15)

    # =====================================================
    # FASE 2: BÚSQUEDA GLOBAL
    # =====================================================

    pendientes = [
        d for d in deportistas
        if d["id"] not in perfiles_procesados
    ]

    print("\n========== FASE 2: BÚSQUEDA GLOBAL ==========")
    print(f"Deportistas pendientes: {len(pendientes)}")
    print(f"Equipos TFRRS disponibles: {len(equipos)}")

    equipos_globales = [
        equipo for equipo in equipos
        if equipo["url"] not in rosters_consultados
    ]

    for numero, equipo in enumerate(equipos_globales, 1):
        if numero % 50 == 0 or numero == 1:
            print(
                f"Búsqueda global {numero}/"
                f"{len(equipos_globales)}: {equipo['nombre']}"
            )

        try:
            atletas_roster = extraer_deportistas_roster(
                equipo["url"]
            )

            rosters_consultados.add(equipo["url"])

            for atleta in atletas_roster:
                for deportista in pendientes:
                    puntuacion = puntuacion_nombre(
                        construir_nombre(deportista),
                        atleta["nombre"],
                    )

                    if puntuacion < 0.80:
                        continue

                    misma_universidad = nombre_equipo_equivalente(
                        deportista.get("universidad"),
                        equipo["nombre"],
                    )

                    if misma_universidad:
                        # Si no se confirmó en fase 1, queda
                        # como candidato para evitar asociaciones
                        # ambiguas o duplicadas.
                        registrar_candidato(
                            deportista,
                            atleta,
                            equipo,
                            puntuacion,
                            "Coincidencia en equipo esperado pendiente de confirmar",
                        )
                    else:
                        registrar_candidato(
                            deportista,
                            atleta,
                            equipo,
                            puntuacion,
                            "Coincidencia en otro equipo TFRRS",
                        )

            time.sleep(0.10)

        except Exception as error:
            errores.append({
                "equipo": equipo["nombre"],
                "url": equipo["url"],
                "error": str(error),
            })

    # =====================================================
    # GUARDAR COINCIDENCIAS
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

    # =====================================================
    # GUARDAR CANDIDATOS SIN DUPLICADOS
    # =====================================================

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
    # DEPORTISTAS SIN COINCIDENCIA
    # =====================================================

    ids_con_candidato = {
        candidato["id"]
        for candidato in datos_candidatos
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
        "pendientes_tfrrs.json",
        sin_coincidencia,
    )

    # =====================================================
    # RESUMEN
    # =====================================================

    perfiles_unicos = {
        registro["url_perfil"]
        for registro in datos_coincidencias
    }

    print("\n========== RESUMEN FINAL ==========")
    print(f"ATLETAS EN SUPABASE: {len(deportistas)}")
    print(f"UNIVERSIDADES: {len(universidades)}")
    print(f"EQUIPOS TFRRS CONSULTADOS: {len(rosters_consultados)}")
    print(f"PERFILES TFRRS ASOCIADOS: {len(perfiles_unicos)}")
    print(f"ATLETAS CON COINCIDENCIA: {len(perfiles_procesados)}")
    print(
        f"ATLETAS SIN COINCIDENCIA CONFIRMADA: "
        f"{len(deportistas) - len(perfiles_procesados)}"
    )
    print(f"CANDIDATOS PARA REVISAR: {len(datos_candidatos)}")
    print(f"SIN CANDIDATOS: {len(sin_coincidencia)}")
    print(f"ROSTERS CON ERROR: {len(errores)}")

    # Comprobación específica de Naiara.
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
                f"{registro['equipo_tfrrs']} | "
                f"{registro['motivo']}"
            )
    else:
        print("Naiara sigue sin coincidencia.")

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
