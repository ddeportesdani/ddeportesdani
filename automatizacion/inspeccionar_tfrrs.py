
from urllib.parse import urljoin

from conectores.tfrrs import descargar_pagina_tfrrs


URL = (
    "https://www.tfrrs.org/teams/"
    "NY_college_f_Albany.html?path=wtrack"
)


def main():
    pagina = descargar_pagina_tfrrs(URL)
    soup = pagina["soup"]

    print("UNIVERSIDAD: UAlbany")
    print("TÍTULO:", pagina["titulo"])
    print("TABLAS:", len(soup.find_all("table")))

    perfiles = {}

    for enlace in soup.find_all("a", href=True):
        href = enlace["href"]

        if "/athletes/" not in href:
            continue

        url_perfil = urljoin(URL, href)
        nombre = enlace.get_text(" ", strip=True)

        if url_perfil not in perfiles:
            perfiles[url_perfil] = nombre

    print("\n--- PERFILES INDIVIDUALES ---")
    print("TOTAL ENCONTRADOS:", len(perfiles))

    for nombre, url in [
        (nombre, url)
        for url, nombre in perfiles.items()
    ]:
        print(f"{nombre} | {url}")


if __name__ == "__main__":
    main()
