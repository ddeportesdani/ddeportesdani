
"""
Inspección de equipos TFRRS para DDeportes Dani.

Consulta Supabase y los directorios TFRRS.
No modifica ningún dato de Supabase.
"""

from difflib import SequenceMatcher
import re
import unicodedata

from conectores.supabase import obtener_deportistas
from conectores.tfrrs import descargar_pagina_tfrrs


DIRECTORIOS = {
    "DI": "https://www.tfrrs.org/leagues/49.html",
    "DII": "https://www.tfrrs.org/leagues/50.html",
    "DIII": "https://www.tfrrs.org/leagues/51.html",
}


# Equivalencias entre universidades de Supabase y equipos TFRRS.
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
    "Erskine Flying Fleet": "Erskine",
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
    "Louisville Cardinals": "Louisville",
    "Lynn Fighting Knights": "Lynn",
    "Manhattan Jaspers and Lady Jaspers": "Manhattan",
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
    "Roberts Wesleyan Redhawks": "Roberts Wesleyan",
    "South Florida Bulls": "South Florida",
    "St. Cloud State University": "St. Cloud State",
    "St. John's Red Storm": "St. John's",
    "St. Thomas Aquinas Spartans": "St. Thomas Aquinas",
    "Temple Owls": "Temple",
    "Tulane Green Wave": "Tulane",
    "UCF Knights": "UCF",
    "ULM Warhawks": "ULM",
    "Utah Tech Trailblazers": "Utah Tech",
    "VCU Rams": "VCU",
    "Wagner Seahawks": "Wagner",
    "Washburn Ichabods": "Washburn",
    "Washington Huskies": "Washington",
    "Washington and Jefferson Presidents": "Washington & Jefferson",
    "Western Michigan University": "Western Michigan",
    "Wichita State Shockers": "Wichita State",
    "Wingate Bulldogs": "Wingate",
    "Wisconsin Lutheran Warriors": "Wisconsin Lutheran",
    "Wofford Terriers": "Wofford",
    "Wyoming Cowboys and Cowgirls": "Wyoming",
    "Youngstown State Penguins": "Youngstown St.",
}


# Equivalencias añadidas tras revisar universidades pendientes.
EQUIVALENCIAS.update({
    "Emporia State Hornets & Lady Hornets": "Emporia St.",
    "FAU Owls": "Florida Atlantic",
    "Louisiana Ragin' Cajuns": "Louisiana",
    "Maryville Saints": "Maryville (Mo.)",
    "Regis Rangers": "Regis (Colo.)",
    "St. Joseph's Bears": "St. Joseph's (Bklyn)",
    "Westminster Griffins": "Westminster (Utah)",

    # Últimas cinco universidades pendientes
    "Cal State Northridge Matadors": "Cal St. Northridge",
    "Lesley University": "Lesley",
    "Southeast Missouri State Redhawks": "SE Missouri",
    "University of Mississippi": "Mississippi",
    "Virginia Cavaliers": "Virginia",
})


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(
        c for c in texto if not unicodedata.combining(c)
    )
    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    return " ".join(texto.split())


def obtener_equipos():
    equipos = []

    for division, url in DIRECTORIOS.items():
        print(f"Consultando directorio {division}...", flush=True)

        pagina = descargar_pagina_tfrrs(url)

        for enlace in pagina["soup"].select('a[href*="/teams/tf/"]'):
            href = enlace.get("href", "").strip()
            nombre = enlace.get_text(" ", strip=True)

            if not href or not nombre:
                continue

            if href.startswith("/"):
                href = "https://www.tfrrs.org" + href

            equipos.append({
                "nombre": nombre,
                "division": division,
                "url": href,
            })

    unicos = {}

    for equipo in equipos:
        unicos[equipo["url"]] = equipo

    return list(unicos.values())


def buscar_equipo(nombre, equipos):
    objetivo = normalizar(nombre)
    candidatos = []

    for equipo in equipos:
        nombre_equipo = normalizar(equipo["nombre"])

        puntuacion = SequenceMatcher(
            None,
            objetivo,
            nombre_equipo
        ).ratio()

        if objetivo == nombre_equipo:
            puntuacion = 1.0

        candidatos.append((puntuacion, equipo))

    candidatos.sort(key=lambda x: x[0], reverse=True)

    return candidatos[:5]


def main():
    deportistas = obtener_deportistas(deporte="atletismo")

    universidades = sorted({
        d.get("universidad", "").strip()
        for d in deportistas
        if d.get("universidad")
    })

    equipos = obtener_equipos()

    print("\n========== RESULTADO ==========")
    print(f"ATLETAS EN SUPABASE: {len(deportistas)}")
    print(f"UNIVERSIDADES: {len(universidades)}")
    print(f"EQUIPOS TFRRS: {len(equipos)}")

    print("\n========== EQUIVALENCIAS CONFIRMADAS ==========")

    pendientes = []

    for universidad in universidades:
        nombre_tfrrs = EQUIVALENCIAS.get(universidad)

        if not nombre_tfrrs:
            pendientes.append(universidad)
            continue

        coincidencias = [
            equipo
            for equipo in equipos
            if normalizar(equipo["nombre"]) == normalizar(nombre_tfrrs)
        ]

        if coincidencias:
            print(f"\n{universidad} -> {nombre_tfrrs}")

            for equipo in coincidencias:
                print(
                    f"  {equipo['division']} | {equipo['url']}"
                )
        else:
            pendientes.append(universidad)

    print("\n========== UNIVERSIDADES PENDIENTES ==========")

    for universidad in pendientes:
        print(f"\n{universidad}")

        candidatos = buscar_equipo(universidad, equipos)
        mostrados = 0

        for puntuacion, equipo in candidatos:
            if puntuacion < 0.35:
                continue

            print(
                f"  {puntuacion:.0%} | "
                f"{equipo['nombre']} | "
                f"{equipo['division']} | "
                f"{equipo['url']}"
            )

            mostrados += 1

        if mostrados == 0:
            print("  Sin candidatos suficientemente similares")

    confirmadas = len(universidades) - len(pendientes)

    print("\n========== RESUMEN ==========")
    print(f"UNIVERSIDADES CONFIRMADAS: {confirmadas}")
    print(f"UNIVERSIDADES PENDIENTES: {len(pendientes)}")

    print(
        "\nProceso terminado. "
        "No se ha escrito nada en Supabase."
    )


if __name__ == "__main__":
    main()
