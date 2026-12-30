#!/usr/bin/env bash
# Crea (o reinicia) un cluster PostgreSQL temporal para pruebas. Uso: tools/db/cluster_prueba.sh [inicio|fin]
# En contenedores que corren como root se ejecuta como el usuario postgres (PostgreSQL no arranca como root).
set -euo pipefail
BIN=$(ls -d /usr/lib/postgresql/*/bin | sort -V | tail -1)
DIR=${PGPRUEBA_DIR:-/tmp/pgprueba}; SOCK=${PGPRUEBA_SOCK:-/tmp/pgprueba_sock}
como() { if [ "$(id -u)" = 0 ]; then runuser -u postgres -- "$@"; else "$@"; fi; }
case "${1:-inicio}" in
  inicio)
    rm -rf "$DIR" "$SOCK"; mkdir -p "$DIR" "$SOCK"; [ "$(id -u)" = 0 ] && chown postgres "$DIR" "$SOCK"
    como "$BIN/initdb" -D "$DIR" -U postgres --auth=trust -E UTF8 --locale=C.UTF-8 >/dev/null
    como "$BIN/pg_ctl" -D "$DIR" -o "-k $SOCK -c listen_addresses=''" -l "$DIR/log" -w start >/dev/null
    como "$BIN/createdb" -h "$SOCK" -U postgres iiec_prueba
    echo "psql -h $SOCK -U postgres -d iiec_prueba" ;;
  fin) como "$BIN/pg_ctl" -D "$DIR" -m fast stop >/dev/null 2>&1 || true; rm -rf "$DIR" "$SOCK" ;;
esac
