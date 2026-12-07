
"""
Conector TFRRS para DDeportes Dani.

- Valida las fuentes TFRRS.
- Prepara resultados para el conector de atletismo.
- Conserva la URL original.
- No realiza descargas ni escrituras en Supabase.
"""

from urllib.parse import urlparse

from conectores.atletismo import normalizar_lote


DOMINIOS_TFRRS = {
    "tfrrs.org",
    "www.tfrrs.org",
}


def validar_url_tfrrs(url):
    """Comprueba que la URL pertenece a TFRRS y utiliza HTTPS."""

    if not url:
        raise ValueError("Falta la URL de TFRRS")

    parsed = urlparse(url)

    if parsed.scheme != "https":
        raise ValueError("La URL debe utilizar HTTPS")

    if parsed.hostname not in DOMINIOS_TFRRS:
        raise ValueError("El dominio no pertenece a TFRRS")

    return url


def preparar_resultados_tfrrs(resultados, url):
    """
    Normaliza resultados previamente obtenidos de una fuente autorizada.

    No descarga páginas ni inventa información.
    """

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
