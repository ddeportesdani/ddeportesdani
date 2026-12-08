
from conectores.tfrrs import descargar_pagina_tfrrs
from conectores.extraer_resultados_tfrrs import extraer_resultados_pagina

URL = (
    "https://www.tfrrs.org/athletes/8935128/"
    "St_Johns_NY/Naiara_Garcia_Moreno"
)


def main():
    pagina = descargar_pagina_tfrrs(URL)

    resultados = extraer_resultados_pagina(
        pagina["soup"],
        temporada="2026-27",
        url=URL,
    )

    print("ATLETA: Naiara Garcia Moreno")
    print("TABLAS:", len(pagina["soup"].find_all("table")))
    print("RESULTADOS EXTRAÍDOS:", len(resultados))
for resultado in resultados:
    print(resultado)
    for resultado in resultados:
        print(resultado)


if __name__ == "__main__":
    main()
