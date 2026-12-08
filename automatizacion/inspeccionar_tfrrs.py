
"""
Identificación de universidades en los directorios TFRRS.

Elimina las mascotas de los nombres de Supabase y compara
las instituciones con los equipos de los directorios.

Solo lectura. No descarga rosters ni modifica Supabase.
"""

import re
import unicodedata
from difflib import SequenceMatcher
from urllib.parse import urljoin

from conectores.supabase import obtener_deportistas
from conectores.tfrrs import descargar_pagina_tfrrs


DIRECTORIOS = {
    "DI": "https://www.tfrrs.org/leagues/49.html",
    "DII": "https://www.tfrrs.org/leagues/50.html",
    "DIII": "https://www.tfrrs.org/leagues/51.html",
}

# Mascotas que aparecen al final de los nombres de Supabase.
MASCOTAS = [
    "hornets and lady hornets",
    "mules and jennies",
    "jaspers and lady jaspers",
    "cowboys and cowgirls",
    "presidents",
    "red wolves",
    "fighting camels",
    "fighting scots",
    "fighting knights",
    "fighting illini",
    "fighting hawks",
    "fighting terriers",
    "fighting owls",
    "golden eagles",
    "golden flashes",
    "great danes",
    "red hawks",
    "redhawks",
    "blue raiders",
    "green wave",
    "flying fleet",
    "fighting griffins",
    "lady jaspers",
    "trailblazers",
    "lumberjacks",
    "ichabods",
    "cardinals",
    "seminoles",
    "explorers",
    "penguins",
    "shockers",
    "seahawks",
    "raggincajuns",
    "raiders",
    "warriors",
    "bulldogs",
    "bruins",
    "eagles",
    "panthers",
    "tigers",
    "bears",
    "hawks",
    "knights",
    "colonels",
    "reddies",
    "trojans",
    "aggies",
    "saints",
    "greyhounds",
    "mavericks",
    "rams",
    "viking",
    "vikings",
    "bengals",
    "vandals",
    "redbirds",
    "cardinals",
    "sharks",
    "sailfish",
    "pioneers",
    "rangers",
    "griffons",
    "griffins",
    "cowboys",
    "terriers",
    "bruins",
    "owls",
    "lions",
    "phoenix",
    "spartans",
    "red storm",
    "huskies",
    "matadors",
    "patriots",
    "flames",
    "blue jays",
    "fighting camels",
    "fighting knights",
    "fighting hawks",
    "fighting owls",
    "fighting scots",
    "fighting fleet",
    "fighting irish",
    "fighting illini",
    "fighting penguins",
    "fighting blue hens",
    "fighting leathernecks",
    "fighting muskies",
    "fighting bees",
    "fighting yankees",
    "fighting saints",
    "fighting falcons",
    "fighting tigers",
    "fighting eagles",
    "fighting bears",
    "fighting cardinals",
    "fighting bulldogs",
    "fighting panthers",
    "fighting pirates",
    "fighting mustangs",
    "fighting colonials",
    "fighting blue jays",
    "fighting scots",
    "fighting redhawks",
    "fighting cougars",
    "fighting ravens",
    "fighting hornets",
    "fighting dragons",
    "fighting knights",
    "fighting falcons",
    "fighting wolves",
    "fighting owls",
    "fighting rams",
    "fighting hawks",
    "fighting warriors",
    "fighting tigers",
    "fighting bulldogs",
    "fighting eagles",
    "fighting lions",
    "fighting bears",
    "fighting spartans",
    "fighting trojans",
    "fighting panthers",
    "fighting cardinals",
    "fighting pioneers",
    "fighting mustangs",
    "fighting pirates",
    "fighting dragons",
    "fighting falcons",
    "fighting cougars",
    "fighting wolves",
    "fighting knights",
    "fighting saints",
    "fighting griffins",
    "fighting redhawks",
    "fighting broncos",
    "fighting blue devils",
    "fighting yellow jackets",
    "fighting gamecocks",
    "fighting wahoos",
    "fighting mountaineers",
    "fighting buckeyes",
    "fighting hoosiers",
    "fighting gators",
    "fighting seminoles",
    "fighting hurricanes",
    "fighting hurricanes",
    "fighting red wolves",
    "fighting trailblazers",
    "fighting lumberjacks",
    "fighting ichabods",
    "fighting reddies",
    "fighting sailfish",
    "fighting sharks",
    "fighting pioneers",
    "fighting rangers",
    "fighting griffons",
    "fighting penguins",
    "fighting shockers",
    "fighting seahawks",
    "fighting cardinals",
    "fighting seminoles",
    "fighting explorers",
    "fighting patriots",
    "fighting matadors",
    "fighting huskies",
    "fighting redbirds",
    "fighting bengals",
    "fighting vandals",
    "fighting greyhounds",
    "fighting saints",
    "fighting phoenix",
    "fighting spartans",
    "fighting colonels",
    "fighting blue raiders",
    "fighting green wave",
    "fighting flying fleet",
    "fighting golden eagles",
    "fighting golden flashes",
    "fighting great danes",
    "fighting red storm",
    "fighting fighting scots",
    "fighting fighting illini",
    "fighting fighting camels",
    "fighting fighting knights",
    "fighting fighting hawks",
    "fighting fighting owls",
    "fighting fighting eagles",
    "fighting fighting bulldogs",
    "fighting fighting panthers",
    "fighting fighting bears",
    "fighting fighting tigers",
    "fighting fighting lions",
    "fighting fighting cardinals",
    "fighting fighting spartans",
    "fighting fighting trojans",
    "fighting fighting pioneers",
    "fighting fighting mustangs",
    "fighting fighting pirates",
    "fighting fighting dragons",
    "fighting fighting falcons",
    "fighting fighting cougars",
    "fighting fighting wolves",
    "fighting fighting saints",
    "fighting fighting griffins",
    "fighting fighting redhawks",
    "fighting fighting broncos",
    "fighting fighting blue devils",
    "fighting fighting yellow jackets",
    "fighting fighting gamecocks",
    "fighting fighting wahoos",
    "fighting fighting mountaineers",
    "fighting fighting buckeyes",
    "fighting fighting hoosiers",
    "fighting fighting gators",
    "fighting fighting seminoles",
    "fighting fighting hurricanes",
    "fighting fighting red wolves",
    "fighting fighting trailblazers",
    "fighting fighting lumberjacks",
    "fighting fighting ichabods",
    "fighting fighting reddies",
    "fighting fighting sailfish",
    "fighting fighting sharks",
    "fighting fighting rangers",
    "fighting fighting griffons",
    "fighting fighting penguins",
    "fighting fighting shockers",
    "fighting fighting seahawks",
    "fighting fighting explorers",
    "fighting fighting patriots",
    "fighting fighting matadors",
    "fighting fighting huskies",
    "fighting fighting redbirds",
    "fighting fighting bengals",
    "fighting fighting vandals",
    "fighting fighting greyhounds",
    "fighting fighting phoenix",
    "fighting fighting colonels",
    "fighting fighting blue raiders",
    "fighting fighting green wave",
    "fighting fighting flying fleet",
    "fighting fighting golden eagles",
    "fighting fighting golden flashes",
    "fighting fighting great danes",
    "fighting fighting red storm",
]


def normalizar(texto):
    texto = unicodedata.normalize(
        "NFKD",
        str(texto or ""),
    )

    texto = "".join(
        c for c in texto
        if not unicodedata.combining(c)
    )

    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)

    return " ".join(texto.split())


def limpiar_universidad(nombre):
    texto = normalizar(nombre)

    for mascota in sorted(
        set(MASCOTAS),
        key=len,
        reverse=True,
    ):
        sufijo = " " + normalizar(mascota)

        if texto.endswith(sufijo):
            texto = texto[:-len(sufijo)].strip()
            break

    return texto


def puntuacion(universidad, equipo):
    a = limpiar_universidad(universidad)
    b = normalizar(equipo)

    if not a or not b:
        return 0

    palabras_a = set(a.split())
    palabras_b = set(b.split())

    coincidencia = (
        len(palabras_a & palabras_b)
        / max(len(palabras_a), len(palabras_b))
    )

    similitud = SequenceMatcher(
        None,
        a,
        b,
    ).ratio()

    # Prioriza palabras compartidas y usa similitud como apoyo.
    return round(
        0.65 * coincidencia + 0.35 * similitud,
        3,
    )


def obtener_equipos():
    equipos = {}

    for division, url in DIRECTORIOS.items():
        print(f"Consultando directorio {division}...")

        pagina = descargar_pagina_tfrrs(url)

        for enlace in pagina["soup"].find_all(
            "a",
            href=True,
        ):
            href = enlace["href"]

            if "/teams/tf/" not in href:
                continue

            nombre = enlace.get_text(
                " ",
                strip=True,
            )

            if not nombre:
                continue

            url_equipo = urljoin(url, href)

            equipos[url_equipo] = {
                "nombre": nombre,
                "division": division,
            }

    return equipos


def main():
    deportistas = obtener_deportistas(
        deporte="atletismo"
    )

    universidades = sorted({
        (d.get("universidad") or "").strip()
        for d in deportistas
        if (d.get("universidad") or "").strip()
    })

    equipos = obtener_equipos()

    print("\n========== CANDIDATOS POR UNIVERSIDAD ==========")
    print("UNIVERSIDADES:", len(universidades))
    print("EQUIPOS TFRRS:", len(equipos))

    for universidad in universidades:
        candidatos = []

        for url, equipo in equipos.items():
            score = puntuacion(
                universidad,
                equipo["nombre"],
            )

            candidatos.append((
                score,
                equipo["nombre"],
                equipo["division"],
                url,
            ))

        candidatos.sort(
            key=lambda x: x[0],
            reverse=True,
        )

        print(f"\n{universidad}")
        print(
            "Nombre sin mascota:",
            limpiar_universidad(universidad),
        )

        for score, nombre, division, url in candidatos[:3]:
            print(
                f"  {score:.3f} | {division} | "
                f"{nombre} | {url}"
            )


if __name__ == "__main__":
    main()
