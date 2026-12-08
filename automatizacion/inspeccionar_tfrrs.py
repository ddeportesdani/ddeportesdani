
from conectores.supabase import obtener_deportistas


def main():
    deportistas = obtener_deportistas(deporte="atletismo")

    universidades = sorted({
        (deportista.get("universidad") or "").strip()
        for deportista in deportistas
        if deportista.get("universidad")
    })

    print("TOTAL UNIVERSIDADES:", len(universidades))
    print("\n--- UNIVERSIDADES ---")

    for universidad in universidades:
        print(universidad)


if __name__ == "__main__":
    main()
