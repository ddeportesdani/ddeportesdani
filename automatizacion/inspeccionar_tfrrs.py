
from conectores.tfrrs import descargar_pagina_tfrrs

URL = (
    "https://www.tfrrs.org/athletes/8935128/"
    "St_Johns_NY/Naiara_Garcia_Moreno"
)


def main():
    pagina = descargar_pagina_tfrrs(URL)
    soup = pagina["soup"]

    print("TITULO:", pagina["titulo"])
    print("TABLAS ENCONTRADAS:", len(soup.find_all("table")))

    for numero, tabla in enumerate(soup.find_all("table"), start=1):
        print(f"\n--- TABLA {numero} ---")

        for fila in tabla.find_all("tr")[:8]:
            celdas = fila.find_all(["th", "td"])
            valores = [
                celda.get_text(" ", strip=True)
                for celda in celdas
            ]
            print(" | ".join(valores))


if __name__ == "__main__":
    main()
