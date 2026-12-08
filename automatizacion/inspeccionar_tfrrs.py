
"""
Inspecciona los equipos TFRRS y cruza sus nombres
con las universidades registradas en Supabase.

No modifica Supabase ni carga resultados.
"""

import re
import sys
import unicodedata

from pathlib import Path
from difflib import SequenceMatcher
from urllib.parse import urljoin

from bs4 import BeautifulSoup


# ============================================================
# RUTA DEL PROYECTO
# ============================================================

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ_PROYECTO))


# ============================================================
# IMPORTS DEL PROYECTO
# ============================================================

from automatizacion.conectores.supabase import obtener_deportistas
from automatizacion.conectores.tfrrs import descargar_pagina_tfrrs


# ============================================================
# DIRECTORIOS TFRRS
# ============================================================

DIRECTORIOS = {
    "DI": "https://www.tfrrs.org/leagues/49.html",
    "DII": "https://www.tfrrs.org/leagues/50.html",
    "DIII": "https://www.tfrrs.org/leagues/51.html",
}


# ============================================================
# EQUIVALENCIAS DE UNIVERSIDADES
# ============================================================

EQUIVALENCIAS = {
    "Albany Great Danes": "UAlbany",
    "Anderson Trojans": "Anderson (S.C.)",
    "Arkansas State Red Wolves": "Arkansas State",
    "Belmont Bruins": "Belmont",
    "Biola Eagles": "Biola",
    "Boston University": "Boston University",
    "Bradley Braves": "Bradley",
    "Bryant Bulldogs": "Bryant",
    "Buffalo Bulls": "Buffalo",
    "Cameron Aggies": "Cameron",
    "Campbell Fighting Camels": "Campbell",
    "Central Michigan University": "Central Michigan",
    "Central Missouri Mules and Jennies": "Central Missouri",
    "Charleston Golden Eagles": "Charleston (W.V.)",
    "Charleston Southern Buccaneers": "Charleston Southern",
    "Christian Brothers Buccaneers": "Christian Bros.",
    "Coker Cobras": "Coker",
    "Converse Valkyries": "Converse",
    "DeSales Bulldogs": "DeSales",
    "Drake Bulldogs": "Drake",
    "Drury Panthers": "Drury",
    "East Stroudsburg Warriors": "East Stroudsburg",
    "Eastern Kentucky Colonels": "Eastern Kentucky",
    "Eastern New Mexico Greyhounds": "Eastern New Mexico",
    "Edinboro Fighting Scots": "Edinboro",
    "Elon Phoenix": "Elon",
    "Emporia State Hornets & Lady Hornets": "Emporia St.",
    "Erskine Flying Fleet": "Erskine",
    "FAU Owls": "Florida Atlantic",
    "FIU Panthers": "FIU",
    "Flagler Saints": "Flagler",
    "Florida State Seminoles": "Florida State",
    "George Mason Patriots": "George Mason",
    "Georgia State Panthers": "Georgia State",
    "Gonzaga Bulldogs": "Gonzaga",
    "Henderson State Reddies": "Henderson St.",
    "Houston Christian Huskies": "Houston Christian",
    "Idaho State Bengals": "Idaho State",
    "Idaho Vandals": "Idaho",
    "Illinois Fighting Illini": "Illinois",
    "Illinois State Redbirds": "Illinois State",
    "Incarnate Word Cardinals": "Incarnate Word",
    "Indianapolis Greyhounds": "Indianapolis",
    "Jacksonville State University": "Jacksonville St.",
    "Kent State Golden Flashes": "Kent State",
    "King Tornado": "King",
    "La Salle Explorers": "La Salle",
    "Lake Erie Storm": "Lake Erie",
    "Lenoir-Rhyne Bears": "Lenoir-Rhyne",
    "Lesley University": "Lesley",
    "Louisiana Ragin' Cajuns": "Louisiana",
    "Louisville Cardinals": "Louisville",
    "Lynn Fighting Knights": "Lynn",
    "Manhattan Jaspers and Lady Jaspers": "Manhattan",
    "Maryville Saints": "Maryville (Mo.)",
    "McNeese Cowboys and Cowgirls": "McNeese State",
    "Memphis Tigers": "Memphis",
    "Mercer Bears": "Mercer",
    "Miami RedHawks": "Miami (Ohio)",
    "Middle Georgia State Knights": "Middle Georgia State",
    "Middle Tennessee Blue Raiders": "Middle Tennessee",
    "Missouri Southern Lions": "Missouri Southern",
    "Missouri Western Griffons": "Missouri Western",
    "Monmouth Hawks": "Monmouth",
    "Mount Olive Trojans": "Mount Olive",
    "Mount St. Mary's University": "Mount St. Mary's",
    "Murray State Racers": "Murray State",
    "NJIT Highlanders": "NJIT",
    "Nicholls Colonels": "Nicholls State",
    "Northern Arizona Lumberjacks": "Northern Arizona",
    "Northern Illinois Huskies": "Northern Illinois",
    "Nova Southeastern Sharks": "Nova Southeastern",
    "Palm Beach Atlantic Sailfish": "Palm Beach Atlantic",
    "Pittsburgh Panthers": "Pittsburgh",
    "Point Park Pioneers": "Point Park",
    "Portland State Vikings": "Portland State",
    "Regis Rangers": "Regis (Colo.)",
    "Roberts Wesleyan Redhawks": "Roberts Wesleyan",
    "South Florida Bulls": "South Florida",
    "Southeast Missouri State Redhawks": "SE Missouri",
    "St. Cloud State University": "St. Cloud State",
    "St. John's Red Storm": "St. John's",
    "St. Joseph's Bears": "St. Joseph's (Bklyn)",
    "St. Thomas Aquinas Spartans": "St. Thomas Aquinas",
    "Temple Owls": "Temple",
    "Tulane Green Wave": "Tulane",
    "UCF Knights": "UCF",
    "ULM Warhawks": "ULM",
    "Utah Tech Trailblazers": "Utah Tech",
    "VCU Rams": "VCU",
    "Virginia Cavaliers": "Virginia",
    "Wagner Seahawks": "Wagner",
    "Washburn Ichabods": "Washburn",
    "Washington Huskies": "Washington",
    "Washington and Jefferson Presidents": "Washington & Jefferson",
    "Western Michigan University": "Western Michigan",
    "Westminster Griffins": "Westminster (Utah)",
    "Wichita State Shockers": "Wichita State",
    "Wingate Bulldogs": "Wingate",
    "Wisconsin Lutheran Warriors": "Wisconsin Lutheran",
    "Wofford Terriers": "Wofford",
    "Wyoming Cowboys and Cowgirls": "Wyoming",
    "Youngstown State Penguins": "Youngstown St.",

    # Últimas universidades pendientes
    "Cal State Northridge Matadors": "CSUN",
    "University of Mississippi": "Ole Miss",
}


# ============================================================
# NORMALIZACIÓN
# ============================================================

def normalizar(texto):
    texto = str(texto or "").strip().lower()

    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    texto = re.sub(r"[^a-z0-9]+", " ", texto)

    return " ".join(texto.split())


# ============================================================
# DESCARGA DE PÁGINAS
# ============================================================

def obtener_html(url):
    contenido = descargar_pagina_tfrrs(url)

    if contenido is None:
        return ""

    if hasattr(contenido, "text"):
        return contenido.text

    if isinstance(contenido, bytes):
        return contenido.decode("utf-8", errors="ignore")

    return str(contenido)


# ============================================================
# OBTENER EQUIPOS DE LOS TRES DIRECTORIOS
# ============================================================

def obtener_equipos():
    equipos = []
    urls_vistas = set()

    for division, url_directorio in DIRECTORIOS.items():

        print(f"Consultando directorio {division}...")

        html = obtener_html(url_directorio)

        if not html:
            print(f"No se pudo descargar el directorio {division}")
            continue

        soup = BeautifulSoup(html, "html.parser")

        for enlace in soup.select('a[href*="/teams/tf/"]'):

            nombre = enlace.get_text(" ", strip=True)
            href = enlace.get("href", "")

            if not nombre or not href:
                continue

            url = urljoin(url_directorio, href)

            if url in urls_vistas:
                continue

            urls_vistas.add(url)

            equipos.append({
                "nombre": nombre,
                "division": division,
                "url": url,
            })

    return equipos


# ============================================================
# BUSCAR CANDIDATOS
# ============================================================

def buscar_equipo(nombre, equipos):

    nombre_normalizado = normalizar(nombre)

    resultados = []

    for equipo in equipos:

        similitud = SequenceMatcher(
            None,
            nombre_normalizado,
            normalizar(equipo["nombre"]),
        ).ratio()

        resultados.append({
            **equipo,
            "similitud": similitud,
        })

    resultados.sort(
        key=lambda equipo: equipo["similitud"],
        reverse=True,
    )

    return resultados[:5]


# ============================================================
# OBTENER UNIVERSIDAD DE CADA DEPORTISTA
# ============================================================

def obtener_nombre_universidad(deportista):

    posibles_campos = (
        "universidad",
        "university",
        "nombre_universidad",
    )

    for campo in posibles_campos:

        valor = deportista.get(campo)

        if isinstance(valor, str) and valor.strip():
            return valor.strip()

    return None


# ============================================================
# PROCESO PRINCIPAL
# ============================================================

def main():

    deportistas = obtener_deportistas()

    universidades = sorted({
        universidad
        for deportista in deportistas
        if (
            universidad := obtener_nombre_universidad(deportista)
        )
    })

    equipos = obtener_equipos()

    print()
    print("========== RESULTADO ==========")
    print(f"ATLETAS EN SUPABASE: {len(deportistas)}")
    print(f"UNIVERSIDADES: {len(universidades)}")
    print(f"EQUIPOS TFRRS: {len(equipos)}")

    equipos_por_nombre = {}

    for equipo in equipos:

        clave = normalizar(equipo["nombre"])

        equipos_por_nombre.setdefault(
            clave,
            [],
        ).append(equipo)

    confirmadas = []
    pendientes = []

    for universidad in universidades:

        alias = EQUIVALENCIAS.get(
            universidad,
            universidad,
        )

        clave = normalizar(alias)

        coincidencias = equipos_por_nombre.get(
            clave,
            [],
        )

        if coincidencias:

            confirmadas.append((
                universidad,
                coincidencias,
            ))

        else:

            candidatos = buscar_equipo(
                alias,
                equipos,
            )

            pendientes.append((
                universidad,
                candidatos,
            ))

    # --------------------------------------------------------
    # EQUIVALENCIAS CONFIRMADAS
    # --------------------------------------------------------

    print()
    print("========== EQUIVALENCIAS CONFIRMADAS ==========")

    for universidad, coincidencias in confirmadas:

        alias = EQUIVALENCIAS.get(
            universidad,
            universidad,
        )

        print()
        print(f"{universidad} -> {alias}")

        for equipo in coincidencias:

            print(
                f"  {equipo['division']} | {equipo['url']}"
            )

    # --------------------------------------------------------
    # UNIVERSIDADES PENDIENTES
    # --------------------------------------------------------

    print()
    print("========== UNIVERSIDADES PENDIENTES ==========")

    for universidad, candidatos in pendientes:

        print()
        print(universidad)

        for equipo in candidatos:

            porcentaje = round(
                equipo["similitud"] * 100
            )

            print(
                f"  {porcentaje}% | "
                f"{equipo['nombre']} | "
                f"{equipo['division']} | "
                f"{equipo['url']}"
            )

    # --------------------------------------------------------
    # RESUMEN
    # --------------------------------------------------------

    print()
    print("========== RESUMEN ==========")

    print(
        f"UNIVERSIDADES CONFIRMADAS: {len(confirmadas)}"
    )

    print(
        f"UNIVERSIDADES PENDIENTES: {len(pendientes)}"
    )

    print()
    print("Proceso terminado")


# ============================================================
# EJECUCIÓN
# ============================================================

if __name__ == "__main__":
    main()
