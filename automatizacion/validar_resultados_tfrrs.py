
"""
Valida el informe de resultados TFRRS.

No modifica Supabase ni altera el informe original.
Comprueba asociaciones, fechas, marcas, duplicados
y el límite de cinco competiciones por perfil.
"""

import json
import re
from collections import Counter
from datetime import date
from pathlib import Path


DIRECTORIO = Path(__file__).resolve().parent

ENTRADA = DIRECTORIO / "resultados_tfrrs_simulacion.json"
SALIDA = DIRECTORIO / "validacion_resultados_tfrrs.json"

CAMPOS_OBLIGATORIOS = (
    "fecha",
    "competicion",
    "prueba",
    "marca",
)

PATRON_MARCA = re.compile(
    r"^(?:\d+(?:\.\d+)?|\d+:\d+(?:\.\d+)?|\d+:\d+:\d+(?:\.\d+)?)$"
)


def cargar_informe():
    if not ENTRADA.exists():
        raise FileNotFoundError(
            f"No existe el archivo: {ENTRADA}"
        )

    with open(ENTRADA, encoding="utf-8") as archivo:
        return json.load(archivo)


def validar_marca(marca):
    if not isinstance(marca, str):
        return False

    return bool(
        PATRON_MARCA.fullmatch(marca.strip())
    )


def validar_fecha(fecha):
    if not isinstance(fecha, str):
        return False

    try:
        date.fromisoformat(fecha.strip())
        return True
    except ValueError:
        return False


def clave_competicion(resultado):
    return (
        resultado.get("fecha"),
        (resultado.get("competicion") or "").strip().lower(),
    )


def clave_resultado(resultado):
    return (
        clave_competicion(resultado),
        (resultado.get("prueba") or "").strip().lower(),
        (resultado.get("marca") or "").strip().lower(),
        resultado.get("puesto"),
        (resultado.get("datos_extra") or {}).get("ronda"),
    )


def main():
    informe = cargar_informe()

    perfiles = informe.get("perfiles", [])

    incidencias = []
    distribucion = Counter()
    modalidades = Counter()

    total_resultados = 0
    total_competiciones = 0
    total_duplicados = 0
    total_campos_vacios = 0
    total_marcas_invalidas = 0
    total_fechas_invalidas = 0
    total_modalidades_no_identificadas = 0

    perfiles_mas_de_cinco = 0
    perfiles_sin_deportista = 0
    perfiles_con_varios_deportistas = 0
    perfiles_sin_url = 0
    perfiles_sin_resultados = 0

    ids_asignados = Counter()
    urls_vistas = set()

    for perfil in perfiles:
        url = perfil.get("url_perfil")
        deportistas = perfil.get("deportistas", [])
        resultados = perfil.get("resultados", [])

        if not url:
            perfiles_sin_url += 1
            incidencias.append({
                "tipo": "perfil_sin_url",
            })

        elif url in urls_vistas:
            incidencias.append({
                "tipo": "url_perfil_repetida",
                "url": url,
            })

        else:
            urls_vistas.add(url)

        if not deportistas:
            perfiles_sin_deportista += 1
            incidencias.append({
                "tipo": "perfil_sin_deportista",
                "url": url,
            })
            continue

        if len(deportistas) != 1:
            perfiles_con_varios_deportistas += 1
            incidencias.append({
                "tipo": "perfil_con_varios_deportistas",
                "url": url,
                "deportistas": deportistas,
            })

        for deportista in deportistas:
            identificador = deportista.get("id")

            if not isinstance(identificador, int) or identificador <= 0:
                incidencias.append({
                    "tipo": "identificador_deportista_invalido",
                    "url": url,
                    "deportista": deportista,
                })
            else:
                ids_asignados[identificador] += 1

        if not resultados:
            perfiles_sin_resultados += 1

        competiciones = {
            clave_competicion(resultado)
            for resultado in resultados
        }

        numero_competiciones = len(competiciones)
        distribucion[numero_competiciones] += 1

        total_competiciones += numero_competiciones
        total_resultados += len(resultados)

        if numero_competiciones > 5:
            perfiles_mas_de_cinco += 1
            incidencias.append({
                "tipo": "mas_de_cinco_competiciones",
                "url": url,
                "numero": numero_competiciones,
            })

        claves = [
            clave_resultado(resultado)
            for resultado in resultados
        ]

        duplicados = len(claves) - len(set(claves))
        total_duplicados += duplicados

        if duplicados:
            incidencias.append({
                "tipo": "resultados_duplicados",
                "url": url,
                "numero": duplicados,
            })

        for resultado in resultados:
            for campo in CAMPOS_OBLIGATORIOS:
                if not resultado.get(campo):
                    total_campos_vacios += 1
                    incidencias.append({
                        "tipo": "campo_obligatorio_vacio",
                        "campo": campo,
                        "url": url,
                    })

            if not validar_fecha(resultado.get("fecha")):
                total_fechas_invalidas += 1
                incidencias.append({
                    "tipo": "fecha_invalida",
                    "url": url,
                    "fecha": resultado.get("fecha"),
                })

            if not validar_marca(resultado.get("marca")):
                total_marcas_invalidas += 1
                incidencias.append({
                    "tipo": "marca_formato_invalido",
                    "url": url,
                    "marca": resultado.get("marca"),
                    "prueba": resultado.get("prueba"),
                })

            modalidad = resultado.get("modalidad")
            modalidades[modalidad or "sin_identificar"] += 1

            if not modalidad:
                total_modalidades_no_identificadas += 1

    ids_repetidos = {
        str(identificador): cantidad
        for identificador, cantidad in ids_asignados.items()
        if cantidad > 1
    }

    for identificador, cantidad in ids_repetidos.items():
        incidencias.append({
            "tipo": "deportista_asociado_a_varios_perfiles",
            "deportista_id": int(identificador),
            "numero_perfiles": cantidad,
        })

    errores_bloqueantes = (
        perfiles_sin_url
        + perfiles_sin_deportista
        + perfiles_con_varios_deportistas
        + total_duplicados
        + total_campos_vacios
        + total_marcas_invalidas
        + total_fechas_invalidas
        + perfiles_mas_de_cinco
        + len(ids_repetidos)
    )

    salida = {
        "perfiles_analizados": len(perfiles),
        "resultados_analizados": total_resultados,
        "competiciones_analizadas": total_competiciones,
        "distribucion_competiciones_por_perfil": {
            str(k): v
            for k, v in sorted(distribucion.items())
        },
        "modalidades": dict(modalidades),
        "perfiles_sin_resultados": perfiles_sin_resultados,
        "perfiles_con_mas_de_cinco_competiciones": perfiles_mas_de_cinco,
        "perfiles_sin_url": perfiles_sin_url,
        "perfiles_sin_deportista": perfiles_sin_deportista,
        "perfiles_con_varios_deportistas": perfiles_con_varios_deportistas,
        "deportistas_asociados_a_varios_perfiles": ids_repetidos,
        "resultados_duplicados": total_duplicados,
        "campos_obligatorios_vacios": total_campos_vacios,
        "marcas_con_formato_invalido": total_marcas_invalidas,
        "fechas_invalidas": total_fechas_invalidas,
        "modalidades_sin_identificar": total_modalidades_no_identificadas,
        "errores_bloqueantes": errores_bloqueantes,
        "apto_para_carga": errores_bloqueantes == 0,
        "incidencias": incidencias,
    }

    with open(SALIDA, "w", encoding="utf-8") as archivo:
        json.dump(
            salida,
            archivo,
            ensure_ascii=False,
            indent=2,
        )

    print("\n========== VALIDACIÓN TFRRS ==========")
    print(f"PERFILES: {len(perfiles)}")
    print(f"RESULTADOS: {total_resultados}")
    print(f"COMPETICIONES: {total_competiciones}")
    print(f"PERFILES SIN DEPORTISTA: {perfiles_sin_deportista}")
    print(f"PERFILES CON VARIOS DEPORTISTAS: {perfiles_con_varios_deportistas}")
    print(f"DEPORTISTAS EN VARIOS PERFILES: {len(ids_repetidos)}")
    print(f"RESULTADOS DUPLICADOS: {total_duplicados}")
    print(f"FECHAS INVÁLIDAS: {total_fechas_invalidas}")
    print(f"MARCAS INVÁLIDAS: {total_marcas_invalidas}")
    print(f"ERRORES BLOQUEANTES: {errores_bloqueantes}")

    print(
        "\nAPTO PARA CARGA:",
        "SÍ" if salida["apto_para_carga"] else "NO",
    )

    print(f"\nInforme generado: {SALIDA}")
    print("No se ha modificado Supabase.")


if __name__ == "__main__":
    main()
