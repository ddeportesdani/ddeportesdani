
"""
Extractor de resultados de perfiles TFRRS.
Extrae resultados individuales y conserva las rondas.
No escribe en Supabase.
"""

import re
from bs4 import BeautifulSoup


MESES = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4,
    "may": 5, "jun": 6, "jul": 7, "aug": 8,
    "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}



def convertir_fecha(texto):
    texto = re.sub(r"\s+", " ", texto.strip())

    patron = r"([A-Za-z]{3})\s+(\d{1,2})(?:\s*-\s*\d{1,2})?,?\s+(\d{4})"
    coincidencia = re.search(patron, texto)

    if not coincidencia:
        return None

    mes = MESES.get(coincidencia.group(1).lower())

    if not mes:
        return None

    dia = int(coincidencia.group(2))
    anio = int(coincidencia.group(3))

    return f"{anio:04d}-{mes:02d}-{dia:02d}"


def convertir_puesto(texto):
    if not texto:
        return None

    coincidencia = re.search(
        r"\b(\d+)(?:st|nd|rd|th)\b",
        texto.lower()
    )

    return int(coincidencia.group(1)) if coincidencia else None
def calcular_temporada(fecha):
    """Calcula la temporada NCAA a partir de la fecha."""

    anio = int(fecha[:4])
    mes = int(fecha[5:7])

    if mes >= 8:
        return f"{anio}-{str(anio + 1)[-2:]}"

    return f"{anio - 1}-{str(anio)[-2:]}"


def extraer_ronda(texto):
    """Extrae la ronda de un resultado TFRRS."""

    if not texto:
        return None

    coincidencia = re.search(
        r"\((P|F|SF|Q)\)",
        texto.upper()
    )

    return coincidencia.group(1) if coincidencia else None

def identificar_modalidad(competicion, prueba):
    texto = f"{competicion or ''} {prueba or ''}".lower()

    if any(x in texto for x in ("cross country", "xc", "(xc)")):
        return "cross_country"

    if "indoor" in texto:
        return "indoor"

    if "outdoor" in texto:
        return "outdoor"

    return None


def parece_marca(texto):
    texto = texto.strip()

    return bool(
        re.fullmatch(
            r"\d{1,2}:\d{2}(?:\.\d+)?|\d+(?:\.\d+)?",
            texto
        )
    )


def extraer_filas_tabla(tabla, url, temporada=None):
    filas = tabla.find_all("tr")
    resultados = []

    competicion = re.sub(
    r"\b[A-Za-z]{3}\s+\d{1,2}(?:\s*-\s*\d{1,2})?,?\s+\d{4}\b",
    "",
    texto_fila
).strip(" -|")

    for fila in filas:
        celdas = fila.find_all(["th", "td"])
        valores = [
            celda.get_text(" ", strip=True)
            for celda in celdas
        ]

            if not valores:
            continue

        texto_fila = " ".join(valores)
        fecha_detectada = convertir_fecha(texto_fila)

        if fecha_detectada:
            fecha = fecha_detectada
            competicion = re.sub(
                r"\b[A-Za-z]{3}\s+\d{1,2}(?:\s*-\s*\d{1,2})?,?\s+\d{4}\b",
                "",
                texto_fila
            ).strip(" -|")
            continue

        if len(valores) == 1:
            ronda = valores[0].strip().upper()

            if ronda in ("(P)", "(F)", "(SF)", "(Q)"):
                ronda_detectada = ronda.strip("()")

                if resultados:
                    resultados[-1]["datos_extra"]["ronda"] = (
                        ronda_detectada
                    )
                else:
                    ronda_pendiente = ronda_detectada

            continue

        if len(valores) != 3:
            continue

        prueba, marca, puesto_texto = valores

        if not prueba or not parece_marca(marca):
            continue

        if not re.match(r"^[A-Za-z0-9xX() -]+$", prueba):
            continue

        anio = fecha[:4] if fecha else str(temporada or "")[:4]

        if not anio:
            continue

        modalidad = identificar_modalidad(competicion, prueba)

        if modalidad is None:
            continue

        resultados.append({
            "temporada": calcular_temporada(fecha) if fecha else temporada or anio,
            "modalidad": modalidad,
            "fecha": fecha,
            "competicion": competicion,
            "prueba": prueba,
            "marca": marca,
            "puesto": convertir_puesto(puesto_texto),
            "fuente": "TFRRS",
            "url_fuente": url,
            "datos_extra": {
               "ronda": ronda_pendiente or extraer_ronda(puesto_texto),
                "puesto_original": puesto_texto or None,
            },
        })

        ronda_pendiente = None

    return resultados


def extraer_resultados_pagina(pagina, temporada=None, url=""):
    if isinstance(pagina, str):
        soup = BeautifulSoup(pagina, "html.parser")
    else:
        soup = pagina

    resultados = []

    for tabla in soup.find_all("table"):
        resultados.extend(
            extraer_filas_tabla(
                tabla,
                url=url,
                temporada=temporada,
            )
        )

    return resultados
