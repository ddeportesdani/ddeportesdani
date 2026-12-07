
"""
Conector TFRRS para DDeportes Dani.
"""

from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup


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
    """Intenta descargar una página pública de TFRRS."""

    validar_url_tfrrs(url)

    respuesta = requests.get(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": (
                "text/html,application/xhtml+xml,"
                "application/xml;q=0.9,*/*;q=0.8"
            ),
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.tfrrs.org/",
        },
        timeout=TIMEOUT,
    )

    if respuesta.status_code == 403:
        raise RuntimeError(
            "TFRRS sigue bloqueando la petición automática (403). "
            "Necesitamos utilizar otra vía de acceso autorizada."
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

    from conectores.atletismo import normalizar_lote
    return normalizar_lote(preparados)
