
import json
from pathlib import Path

from conectores.supabase import obtener_deportistas

DIRECTORIO = Path(__file__).resolve().parent

def main():
    deportistas = obtener_deportistas(deporte="baloncesto")

    masculinos = []
    femeninos = []
    sin_sexo = []
    valores_invalidos = []

    for d in deportistas:
        sexo = (d.get("sexo") or "").strip().lower()

        if sexo == "masculino":
            masculinos.append(d)
        elif sexo == "femenino":
            femeninos.append(d)
        elif not sexo:
            sin_sexo.append(d)
        else:
            valores_invalidos.append({
                "id": d.get("id"),
                "nombre": d.get("nombre"),
                "apellido": d.get("apellido"),
                "sexo": sexo,
            })

    informe = {
        "total_deportistas": len(deportistas),
        "masculinos": len(masculinos),
        "femeninos": len(femeninos),
        "sin_sexo": len(sin_sexo),
        "valores_invalidos": len(valores_invalidos),
        "pendientes": [
            {
                "id": d.get("id"),
                "nombre": d.get("nombre"),
                "apellido": d.get("apellido"),
                "universidad": d.get("universidad"),
                "temporada": d.get("temporada"),
            }
            for d in sin_sexo
        ],
        "invalidos": valores_invalidos,
        "escritura_supabase": False,
    }

    ruta = DIRECTORIO / "auditoria_sexo_baloncesto.json"

    with ruta.open("w", encoding="utf-8") as archivo:
        json.dump(informe, archivo, ensure_ascii=False, indent=2)

    print("AUDITORÍA DE SEXO")
    print(f"Total: {len(deportistas)}")
    print(f"Masculinos: {len(masculinos)}")
    print(f"Femeninos: {len(femeninos)}")
    print(f"Sin sexo: {len(sin_sexo)}")
    print(f"Valores inválidos: {len(valores_invalidos)}")
    print("Supabase: solo lectura")

if __name__ == "__main__":
    main()
