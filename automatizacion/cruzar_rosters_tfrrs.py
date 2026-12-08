
"""
Cruza los deportistas de Supabase con los rosters de TFRRS.

Solo lectura:
- No modifica Supabase.
- No guarda estadísticas.
- No modifica perfiles.
- Guarda las coincidencias en un JSON para el siguiente proceso.
"""

import json
import re
import time
import unicodedata
from pathlib import Path

from conectores.supabase import obtener_deportistas
from conectores.tfrrs import descargar_pagina_tfrrs
from inspeccionar_tfrrs import EQUIVALENCIAS, obtener_equipos


def normalizar_nombre(nombre):
    texto = unicodedata.normalize("NFKD", str(nombre or ""))
    texto = "".join(
        c for c in texto if not unicodedata.combining(c)
    )
    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    return " ".join(texto.split())


def clave_nombre(nombre):
    """
    Compara los nombres sin depender del orden de las palabras.
    Ejemplo: Angel Galan = Galan, Angel.
    """
    return tuple(sorted(normalizar_nombre(nombre).split()))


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


def guardar_coincidencias(coincidencias):
    """
    Guarda las coincidencias en JSON.
    Elimina duplicados por ID de Supabase y URL TFRRS.
    """
    archivo_salida = (
        Path(__file__).resolve().parent
        / "coincidencias_tfrrs.json"
    )

    unicos = {}

    for resultados in coincidencias.values():
        for resultado in resultados:
            clave = (
                resultado["id"],
                resultado["url_perfil"],
            )
            unicos[clave] = resultado

    datos = list(unicos.values())

    with open(archivo_salida, "w", encoding="utf-8") as archivo:
        json.dump(
            datos,
            archivo,
            ensure_ascii=False,
            indent=2,
        )

    print(f"\nArchivo generado: {archivo_salida}")
    print(f"Registros guardados: {len(datos)}")
    print(
        "Perfiles TFRRS únicos: "
        f"{len({r['url_perfil'] for r in datos})}"
    )


def main():
    deportistas = obtener_deportistas(deporte="atletismo")
    equipos = obtener_equipos()

    universidades = sorted({
        d.get("universidad", "").strip()
        for d in deportistas
        if d.get("universidad")
    })

    # Índice de atletas de Supabase.
    indice = {}

    for deportista in deportistas:
        nombre = " ".join(
            parte for parte in (
                deportista.get("nombre"),
                deportista.get("apellido"),
            ) if parte
        ).strip()

        clave = clave_nombre(nombre)

        if clave:
            indice.setdefault(clave, []).append({
                "id": deportista["id"],
                "nombre": nombre,
                "universidad": deportista.get("universidad"),
            })

    coincidencias = {}
    perfiles_consultados = set()
    rosters_consultados = 0
    errores = []

    for universidad in universidades:
        nombre_tfrrs = EQUIVALENCIAS.get(universidad)

        if not nombre_tfrrs:
            continue

        equipos_universidad = [
            equipo for equipo in equipos
            if normalizar_nombre(equipo["nombre"])
            == normalizar_nombre(nombre_tfrrs)
        ]

        for equipo in equipos_universidad:
            url = equipo["url"]

            if url in perfiles_consultados:
                continue

            perfiles_consultados.add(url)
            rosters_consultados += 1

            try:
                atletas_roster = extraer_deportistas_roster(url)

                for atleta in atletas_roster:
                    clave = clave_nombre(atleta["nombre"])

                    if clave not in indice:
                        continue

                    for deportista in indice[clave]:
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

                time.sleep(0.25)

            except Exception as error:
                errores.append({
                    "universidad": universidad,
                    "url": url,
                    "error": str(error),
                })

    # Guardar las coincidencias para el siguiente proceso.
    guardar_coincidencias(coincidencias)

    print("\n========== RESULTADO DEL CRUCE ==========")
    print(f"ATLETAS EN SUPABASE: {len(deportistas)}")
    print(f"UNIVERSIDADES: {len(universidades)}")
    print(f"ROSTERS CONSULTADOS: {rosters_consultados}")
    print(
        "PERFILES TFRRS ENCONTRADOS: "
        f"{sum(1 for _ in coincidencias)}"
    )

    atletas_unicos = 0
    atletas_repetidos = 0

    print("\n========== COINCIDENCIAS ==========")

    for deportista_id, resultados in sorted(coincidencias.items()):
        urls = {r["url_perfil"] for r in resultados}

        if len(urls) == 1:
            atletas_unicos += 1
        else:
            atletas_repetidos += 1

        for resultado in resultados:
            print(
                f"\nID {resultado['id']} | "
                f"{resultado['universidad']}"
            )
            print(
                f"  Supabase: {resultado['nombre']} | "
                f"TFRRS: {resultado['nombre_tfrrs']}"
            )
            print(
                f"  {resultado['division']} | "
                f"{resultado['url_perfil']}"
            )

    encontrados = set(coincidencias)

    print("\n========== ATLETAS SIN COINCIDENCIA ==========")

    for deportista in deportistas:
        if deportista["id"] not in encontrados:
            print(
                f"ID {deportista['id']} | "
                f"{deportista.get('universidad')} | "
                f"{deportista.get('nombre')} "
                f"{deportista.get('apellido')}"
            )

    print("\n========== RESUMEN ==========")
    print(f"ATLETAS CON COINCIDENCIA: {atletas_unicos}")
    print(
        "ATLETAS CON VARIAS COINCIDENCIAS: "
        f"{atletas_repetidos}"
    )
    print(
        "ATLETAS SIN COINCIDENCIA: "
        f"{len(deportistas) - len(encontrados)}"
    )
    print(f"ROSTERS CON ERROR: {len(errores)}")

    if errores:
        print("\n========== ERRORES ==========")

        for error in errores:
            print(
                f"{error['universidad']} | "
                f"{error['url']} | {error['error']}"
            )

    print("\nProceso terminado. No se ha escrito nada en Supabase.")


if __name__ == "__main__":
    main()
