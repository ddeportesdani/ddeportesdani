
"""
Extractor de resultados de perfiles TFRRS.

Agrupa resultados por competición, elimina duplicados
y selecciona las cinco competiciones más recientes.

No escribe en Supabase.
"""

import re
import unicodedata

from bs4 import BeautifulSoup


MESES = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


def convertir_fecha(texto):
    texto = re.sub(r"\s+", " ", texto.strip())

    patron = (
        r"([A-Za-z]{3})\s+(\d{1,2})"
        r"(?:\s*-\s*\d{1,2})?,?\s+(\d{4})"
    )

    coincidencia = re.search(patron, texto)

    if not coincidencia:
        return None

    mes = MESES.get(coincidencia.group(1).lower())

    if not mes:
        return None

    dia = int(coincidencia.group(2))
    anio = int(coincidencia.group(3))

    return f"{anio:04d}-{mes:02d}-{dia:02d}"


def calcular_temporada(fecha):
    anio = int(fecha[:4])
    mes = int(fecha[5:7])

    if mes >= 8:
        return f"{anio}-{str(anio + 1)[-2:]}"

    return f"{anio - 1}-{str(anio)[-2:]}"


def convertir_puesto(texto):
    if not texto:
        return None

    coincidencia = re.search(
        r"\b(\d+)(?:st|nd|rd|th)\b",
        texto.lower(),
    )

    return int(coincidencia.group(1)) if coincidencia else None


def extraer_ronda(texto):
    if not texto:
        return None

    coincidencia = re.search(
        r"\((P|F|SF|Q)\)",
        texto.upper(),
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
            texto,
        )
    )


def normalizar_nombre_competicion(nombre):
    nombre = unicodedata.normalize("NFKD", nombre or "")

    nombre = "".join(
        caracter
        for caracter in nombre
        if not unicodedata.combining(caracter)
    )

    nombre = nombre.lower()

    nombre = re.sub(
        r"\b(inv|invitational)\b",
        "invitational",
        nombre,
    )

    nombre = re.sub(
        r"\bchampionships?\b",
        "championship",
        nombre,
    )

    nombre = re.sub(r"[^a-z0-9]+", " ", nombre)

    return re.sub(r"\s+", " ", nombre).strip()


def generar_clave_competicion(resultado):
    nombre = normalizar_nombre_competicion(
        resultado.get("competicion")
    )

    fecha = resultado.get("fecha") or ""

    return fecha, nombre


def extraer_filas_tabla(tabla, url, temporada=None):
    resultados = []

    competicion = None
    fecha = None
    ronda_pendiente = None

    for fila in tabla.find_all("tr"):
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
                r"\b[A-Za-z]{3}\s+\d{1,2}"
                r"(?:\s*-\s*\d{1,2})?,?\s+\d{4}\b",
                "",
                texto_fila,
            ).strip(" -|")

            continue

        if len(valores) == 1:
            ronda = valores[0].strip().upper()

            if ronda in ("(P)", "(F)", "(SF)", "(Q)"):
                if resultados:
                    resultados[-1]["datos_extra"]["ronda"] = (
                        ronda.strip("()")
                    )
                else:
                    ronda_pendiente = ronda.strip("()")

            continue

        if len(valores) != 3:
            continue

        prueba, marca, puesto_texto = valores

        if not prueba or not parece_marca(marca):
            continue

        if not re.match(r"^[A-Za-z0-9xX() -]+$", prueba):
            continue

        if not fecha:
            continue

        modalidad = identificar_modalidad(
            competicion,
            prueba,
        )

        resultados.append({
            "temporada": calcular_temporada(fecha),
            "modalidad": modalidad,
            "fecha": fecha,
            "competicion": competicion,
            "prueba": prueba,
            "marca": marca,
            "puesto": convertir_puesto(puesto_texto),
            "fuente": "TFRRS",
            "url_fuente": url,
            "datos_extra": {
                "ronda": (
                    ronda_pendiente
                    or extraer_ronda(puesto_texto)
                ),
                "puesto_original": puesto_texto or None,
            },
        })

        ronda_pendiente = None

    return resultados


def eliminar_duplicados(resultados):
    unicos = {}

    for resultado in resultados:
        clave = (
            generar_clave_competicion(resultado),
            resultado.get("prueba"),
            resultado.get("marca"),
            resultado.get("puesto"),
            (resultado.get("datos_extra") or {}).get("ronda"),
        )

        if clave not in unicos:
            unicos[clave] = resultado

    return list(unicos.values())


def agrupar_competiciones(resultados):
    grupos = {}

    for resultado in eliminar_duplicados(resultados):
        clave = generar_clave_competicion(resultado)

        if clave not in grupos:
            grupos[clave] = {
                "fecha": resultado.get("fecha"),
                "competicion": resultado.get("competicion"),
                "resultados": [],
            }

        grupos[clave]["resultados"].append(resultado)

    return sorted(
        grupos.values(),
        key=lambda grupo: grupo["fecha"] or "",
        reverse=True,
    )


def seleccionar_competiciones_recientes(resultados, limite=5):
    grupos = agrupar_competiciones(resultados)

    seleccionados = grupos[:limite]

    return [
        resultado
        for grupo in seleccionados
        for resultado in grupo["resultados"]
    ]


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

    return seleccionar_competiciones_recientes(
        resultados,
        limite=5,
    )
