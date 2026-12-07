
"""
Conector TFRRS para DDeportes Dani.
Descarga páginas y prepara resultados sin escribir en Supabase.
"""

from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from conectores.atletismo import normalizar_lote


DOMINIOS_TFRRS = {"tfrrs.org", "www.tfrrs.org"}
TIMEOUT = 25


def validar_url_tfrrs(url):
    if not url:
        raise ValueError("Falta la URL de TFRRS")

    parsed = urlparse(url)

    if parsed.scheme != "https":
        raise ValueError("La URL debe utilizar HTTPS")

    if parsed.hostname not in DOMINIOS_TFRRS:
        raise ValueError("El dominio no pertenece a TFRRS")

    return url


def descargar_pagina_tfrrs(url):
    """Descarga una página pública de TFRRS."""

    validar_url_tfrrs(url)

    respuesta = requests.get(
        url,
        headers={
            "User-Agent": "DDeportesDani/1.0 (sports statistics)"
        },
        timeout=TIMEOUT,
    )

    respuesta.raise_for_status()

    if not respuesta.text.strip():
        raise ValueError("La página TFRRS está vacía")

    soup = BeautifulSoup(respuesta.text, "html.parser")

    titulo = soup.title.get_text(" ", strip=True) if soup.title else ""

    texto = soup.get_text(" ", strip=True)

    if not texto:
        raise ValueError("No se pudo extraer texto de TFRRS")

    return {
        "url": url,
        "titulo": titulo,
        "html": respuesta.text,
        "texto": texto,
        "soup": soup,
    }


def preparar_resultados_tfrrs(resultados, url):
    validar_url_tfrrs(url)

    if not isinstance(resultados, list):
        raise ValueError("Los resultados deben estar en una lista")

    preparados = []

    for resultado in resultados:
        if not isinstance(resultado, dict):
            raise ValueError("Cada resultado debe ser un objeto")

        datos = dict(resultado)
        datos["fuente"] = "TFRRS"
        datos["url_fuente"] = url
        preparados.append(datos)

    return normalizar_lote(preparados)
