
"""
Valida el informe de resultados TFRRS.

No modifica Supabase ni altera el informe original.
"""

import json
import re
from collections import Counter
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

    marca = marca.strip()

    return bool(
        re.fullmatch(
            r"\d{1,2}:\d{2}(?:\.\d+)?|\d+(?:\.\d+)?",
            marca,
        )
    )


def clave_competicion(resultado):
    return (
        resultado.get("fecha"),
        (resultado.get("competicion") or "").strip().lower(),
    )


def clave_resultado(resultado):
    return (
        clave_competicion(resultado),
        resultado.get("prueba"),
        resultado.get("marca"),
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
    total_modalidades_no_identificadas = 0
    perfiles_mas_de_cinco = 0

    for perfil in perfiles:
        deportistas = perfil.get("deportistas", [])
        resultados = perfil.get("resultados", [])

        if not deportistas:
            incidencias.append({
                "tipo": "perfil_sin_deportista",
                "url": perfil.get("url_perfil"),
            })
            continue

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
                "url": perfil.get("url_perfil"),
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
                "url": perfil.get("url_perfil"),
                "numero": duplicados,
            })

        for resultado in resultados:
            for campo in CAMPOS_OBLIGATORIOS:
                if not resultado.get(campo):
                    total_campos_vacios += 1
                    incidencias.append({
                        "tipo": "campo_obligatorio_vacio",
                        "campo": campo,
                        "url": perfil.get("url_perfil"),
                        "resultado": resultado,
                    })

            if not validar_marca(resultado.get("marca")):
                total_marcas_invalidas += 1
                incidencias.append({
                    "tipo": "marca_formato_invalido",
                    "url": perfil.get("url_perfil"),
                    "marca": resultado.get("marca"),
                    "prueba": resultado.get("prueba"),
                })

            modalidad = resultado.get("modalidad")
            modalidades[modalidad or "sin_identificar"] += 1

            if not modalidad:
                total_modalidades_no_identificadas += 1

    salida = {
        "perfiles_analizados": len(perfiles),
        "resultados_analizados": total_resultados,
        "competiciones_analizadas": total_competiciones,
        "distribucion_competiciones_por_perfil": {
            str(k): v
            for k, v in sorted(distribucion.items())
        },
        "modalidades": dict(modalidades),
        "perfiles_con_mas_de_cinco_competiciones": (
            perfiles_mas_de_cinco
        ),
        "resultados_duplicados": total_duplicados,
        "campos_obligatorios_vacios": total_campos_vacios,
        "marcas_con_formato_invalido": total_marcas_invalidas,
        "modalidades_sin_identificar": (
            total_modalidades_no_identificadas
        ),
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
    print(f"PERFILES ANALIZADOS: {len(perfiles)}")
    print(f"RESULTADOS: {total_resultados}")
    print(f"COMPETICIONES: {total_competiciones}")

    print("\nCOMPETICIONES POR DEPORTISTA:")
    for numero, cantidad in sorted(distribucion.items()):
        print(f"  {numero}: {cantidad} deportistas")

    print("\nMODALIDADES:")
    for modalidad, cantidad in sorted(modalidades.items()):
        print(f"  {modalidad}: {cantidad}")

    print("\n========== INCIDENCIAS ==========")
    print(f"Perfiles con más de cinco competiciones: {perfiles_mas_de_cinco}")
    print(f"Resultados duplicados: {total_duplicados}")
    print(f"Campos obligatorios vacíos: {total_campos_vacios}")
    print(f"Marcas con formato inválido: {total_marcas_invalidas}")
    print(f"Modalidades sin identificar: {total_modalidades_no_identificadas}")

    print(f"\nInforme generado: {SALIDA}")
    print("No se ha modificado Supabase.")


if __name__ == "__main__":
    main()
