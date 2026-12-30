#!/usr/bin/env bash
# Reconstruye desde cero la base de prueba: cluster temporal + migraciones + semillas + carga de datos reales.
# Uso: bash tools/db/reconstruir_prueba.sh <raiz_repo> [raiz_repo_alterna] ; variable SIN_POSTGIS=1 si el servidor no tiene PostGIS.
set -euo pipefail
cd "$(dirname "$0")/../.."
# IIEC_PSQL: usar una base ya existente (p. ej. el servicio PostGIS del CI) en lugar de crear un cluster temporal.
if [ -n "${IIEC_PSQL:-}" ]; then PSQL="$IIEC_PSQL"; else PSQL=$(bash tools/db/cluster_prueba.sh inicio); fi
SP=""; [ "${SIN_POSTGIS:-0}" = 1 ] && SP="--sin-postgis"
python3 -I tools/db/aplicar_migraciones.py --psql "$PSQL" $SP
for s in db/semillas/S*.sql; do $PSQL -v ON_ERROR_STOP=1 -q -f "$s"; done
R=(); for r in "$@"; do R+=(--repo "$r"); done
python3 -I tools/db/cargar_datos_reales.py --psql "$PSQL" "${R[@]}" $SP
echo "$PSQL" > /tmp/pgprueba_psql
