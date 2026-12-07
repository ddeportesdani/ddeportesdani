
"""Auditoría inicial del sistema NCAA. No escribe ni modifica datos de Supabase."""

from __future__ import annotations

import csv
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "salida"
OUT.mkdir(exist_ok=True)

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")

PAGE_SIZE = 500


class SupabaseREST:
    def __init__(self):
        if not SUPABASE_URL or not SUPABASE_KEY:
            raise RuntimeError(
                "Faltan SUPABASE_URL y SUPABASE_SERVICE_ROLE_KEY en el entorno."
            )

        self.headers = {
            "apikey": SUPABASE_KEY,
            "Authorization": f"Bearer {SUPABASE_KEY}",
        }

    def rows(self, table: str, select: str):
        all_rows = []
        offset = 0

        url = f"{SUPABASE_URL}/rest/v1/{table}"

        while True:
            params = {
                "select": select,
                "limit": PAGE_SIZE,
                "offset": offset,
            }

            response = requests.get(
                url,
                headers=self.headers,
                params=params,
                timeout=60,
            )

            if not response.ok:
                raise RuntimeError(
                    f"Supabase {response.status_code}: {response.text}"
                )

            batch = response.json()

            if not isinstance(batch, list):
                raise RuntimeError(
                    f"Respuesta inesperada de Supabase en la tabla {table}."
                )

            all_rows.extend(batch)

            if len(batch) < PAGE_SIZE:
                break

            offset += PAGE_SIZE

        return all_rows


def main():
    db = SupabaseREST()

    athletes = db.rows(
        "deportistas",
        "id,nombre,apellido,deporte,universidad,division,temporada,estadisticas,calendario",
    )

    relations = db.rows(
        "deportista_deportes",
        "deportista_id,deporte_clave",
    )

    source_rows = db.rows(
        "fuentes_deportivas",
        "deporte_clave,nombre,tipo,url_base,activa,prioridad,configuracion",
    )

    sports_by_athlete = defaultdict(list)

    for rel in relations:
        sports_by_athlete[rel["deportista_id"]].append(
            rel["deporte_clave"]
        )

    sources_by_sport = defaultdict(list)

    for source in source_rows:
        if source.get("activa"):
            sources_by_sport[source["deporte_clave"]].append(source)

    records = []

    for athlete in athletes:
        keys = sports_by_athlete.get(athlete["id"], [])

        for sport_key in keys:
            configured = sources_by_sport.get(sport_key, [])

            records.append({
                "deportista_id": athlete["id"],
                "nombre": athlete.get("nombre", ""),
                "apellido": athlete.get("apellido", ""),
                "universidad": athlete.get("universidad", ""),
                "division": athlete.get("division", ""),
                "deporte_original": athlete.get("deporte", ""),
                "deporte_clave": sport_key,
                "temporada": athlete.get("temporada", ""),
                "tiene_estadisticas": bool(athlete.get("estadisticas")),
                "tiene_calendario": bool(athlete.get("calendario")),
                "fuentes_activas": len(configured),
                "estado_fuente": (
                    "CONFIGURADA" if configured else "PENDIENTE_DE_FUENTE"
                ),
            })

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    json_path = OUT / f"auditoria_ncaa_{timestamp}.json"
    csv_path = OUT / f"auditoria_ncaa_{timestamp}.csv"

    summary = {
        "generado_utc": timestamp,
        "modo": "AUDITORIA_SOLO_LECTURA",
        "deportistas": len(athletes),
        "asociaciones_deportivas": len(relations),
        "disciplinas_con_relacion": len({
            r["deporte_clave"] for r in relations
        }),
        "asociaciones_con_fuente_activa": sum(
            1 for r in records if r["fuentes_activas"]
        ),
        "asociaciones_pendientes_de_fuente": sum(
            1 for r in records if not r["fuentes_activas"]
        ),
        "fuentes_activas": len([
            s for s in source_rows if s.get("activa")
        ]),
        "por_deporte": dict(
            Counter(r["deporte_clave"] for r in records)
        ),
        "registros": records,
    }

    json_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=(
                list(records[0].keys())
                if records
                else ["deportista_id"]
            ),
        )
        writer.writeheader()
        writer.writerows(records)

    print(
        json.dumps(
            {k: v for k, v in summary.items() if k != "registros"},
            ensure_ascii=False,
            indent=2,
        )
    )

    print(
        f"Auditoría guardada: {json_path.name} y {csv_path.name}"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
