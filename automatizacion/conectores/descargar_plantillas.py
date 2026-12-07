
import requests
from urllib.parse import urlparse


TIMEOUT = 20

DOMINIOS_PERMITIDOS = {
    "wagnerathletics.com",
}


def validar_url_plantilla(url):
    if not url:
        raise ValueError("Falta la URL de la plantilla")

    parsed = urlparse(url)

    if parsed.scheme != "https":
        raise ValueError("La URL debe utilizar HTTPS")

    if parsed.hostname not in DOMINIOS_PERMITIDOS:
        raise ValueError("Dominio no autorizado")

    return url


def descargar_html(url, autorizado=False):
    if not autorizado:
        raise PermissionError(
            "La descarga requiere autorización previa de la fuente"
        )

    validar_url_plantilla(url)

    respuesta = requests.get(
        url,
        timeout=TIMEOUT,
        headers={
            "User-Agent": "DDeportesDani/1.0 (contacto: ddeportesdani.com)"
        },
    )

    respuesta.raise_for_status()

    if not respuesta.text.strip():
        raise ValueError("La página no contiene HTML")

    return respuesta.text
