
from collections import defaultdict

from conectores.supabase import obtener_deportistas


def main():
    deportistas = obtener_deportistas(deporte="atletismo")

    universidades = defaultdict(list)

    for deportista in deportistas:
        universidad = (
            deportista.get("universidad") or "SIN UNIVERSIDAD"
        ).strip()

        nombre = " ".join(
            parte
            for parte in (
                deportista.get("nombre"),
                deportista.get("apellido"),
            )
            if parte
        ).strip()

        universidades[universidad].append({
            "id": deportista["id"],
            "nombre": nombre,
        })

    print("\n--- INVENTARIO DE ATLETAS NCAA ---")
    print("TOTAL DE ATLETAS:", len(deportistas))
    print("TOTAL DE UNIVERSIDADES:", len(universidades))

    for universidad in sorted(universidades):
        atletas = universidades[universidad]

        print(f"\n{universidad} | {len(atletas)} atletas")

        for atleta in atletas:
            print(
                f"  ID {atleta['id']} | {atleta['nombre']}"
            )


if __name__ == "__main__":
    main()
