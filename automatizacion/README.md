# Automatización NCAA — fase 1 (auditoría segura)

Esta fase consulta Supabase en modo **solo lectura**. No actualiza `deportistas`, no inserta historial y no cambia calendarios.

## Configuración en GitHub

En el repositorio, abre **Settings → Secrets and variables → Actions → New repository secret** y crea:

- `SUPABASE_URL`: URL del proyecto Supabase.
- `SUPABASE_SERVICE_ROLE_KEY`: clave `service_role` del proyecto. Se utiliza únicamente en el runner de GitHub Actions para leer también `fuentes_deportivas`, cuya política RLS actual es administrativa.

**Seguridad:** esta clave tiene privilegios elevados. Guárdala exclusivamente como GitHub Actions Secret. Nunca la pongas en archivos, commits, JavaScript del navegador ni mensajes. El script de esta fase solo realiza peticiones GET; la escritura se implementará después de validar los conectores.

## Ejecución

GitHub Actions ejecuta la auditoría cada día a las 05:15 UTC o manualmente desde **Actions → Auditoría NCAA (solo lectura) → Run workflow**.

El informe CSV/JSON queda disponible como artefacto de la ejecución. Incluye asociaciones atleta-disciplina y si cada disciplina tiene al menos una fuente activa en `fuentes_deportivas`.

## Siguiente fase: conectores y escritura controlada

No se habilita ninguna escritura hasta definir y probar un conector autorizado por deporte, su cobertura histórica, formato de resultados, atribución de fuente y reglas de actualización. La NCAA no ofrece una API pública oficial documentada para todos los deportes; el catálogo público de NCAA.com cubre solo parte de las disciplinas. No se debe asumir que un endpoint comunitario cubre los 27 deportes ni que autoriza redistribuir sus datos.

Cuando los conectores estén validados, la siguiente fase añadirá un modo de simulación, deduplicación por fingerprint, escritura en `estadisticas_historial` y actualización compatible de los resúmenes que consume la web. Las credenciales de escritura deberán guardarse en un secreto `SUPABASE_SERVICE_ROLE_KEY` y usarse exclusivamente en el runner; nunca en JavaScript del navegador.
