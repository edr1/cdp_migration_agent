#!/usr/bin/env bash
# Crea las tablas CrowdStrike (CRWD) en db_consulting y carga los lotes generados por
# data_generator/generate_crwd.py (make data / make data-crwd). Requiere el origen arriba (make source-up).
#
# Variables:
#   ALL=1     recarga TODOS los lotes de data/source/crwd/ (el 1o con OVERWRITE, el resto se agrega).
#             Es lo que usa "make source-load": idempotente, se puede repetir sin duplicar.
#   BATCH=N   lote a agregar (por defecto: el ultimo en data/source/crwd/); se ignora con ALL=1
#   RESET=1   el lote reemplaza el contenido de las tablas CRWD (por defecto: agrega)
#   FORCE=1   agrega el lote aunque ya se haya cargado antes (duplica registros)
#   NO_REFRESH=1  no ejecuta INVALIDATE METADATA en Impala (lo hace quien llama)
set -euo pipefail
cd "$(dirname "$0")/.."

COMPOSE="docker compose --env-file .env -f docker/cloudera/docker-compose.yml"
BEELINE="/opt/hive/bin/beeline -u jdbc:hive2://localhost:10000/ -n hive --silent=true"
CRWD_ROOT="data/source/crwd"

hive_sql() { $COMPOSE exec -T hiveserver2 $BEELINE "$@"; }

load_batch() {  # $1 = numero de lote, $2 = "INTO" | "OVERWRITE INTO"
  local part batch_dir
  part=$(printf '%04d' "$1")
  batch_dir="$CRWD_ROOT/batch_$part"
  [ -f "$batch_dir/manifest.json" ] || { echo "No existe $batch_dir/manifest.json" >&2; exit 1; }
  echo ">>> Cargando lote CRWD $part desde $batch_dir ($2)"
  hive_sql --hivevar "crwd_dir=/opt/cdp/$batch_dir" --hivevar "load_mode=$2" \
    -f /opt/cdp/sql/source/11_load_crowdstrike.sql
}

BATCHES=$(ls -d "$CRWD_ROOT"/batch_* 2>/dev/null | sed 's/.*batch_0*//' | sort -n || true)
if [ -z "$BATCHES" ]; then
  echo "No hay lotes en $CRWD_ROOT. Ejecuta primero: make data (o make data-crwd / make crwd)" >&2
  exit 1
fi

echo ">>> Creando bases y tablas CrowdStrike (si no existen)"
hive_sql -f /opt/cdp/sql/source/01_create_databases.sql
hive_sql -f /opt/cdp/sql/source/04_db_consulting_crowdstrike.sql

if [ "${ALL:-0}" = "1" ]; then
  mode="OVERWRITE INTO"
  for b in $BATCHES; do
    load_batch "$b" "$mode"
    mode="INTO"
  done
  LOADED="lotes $(echo $BATCHES | tr ' ' ',')"
else
  BATCH=${BATCH:-$(echo "$BATCHES" | tail -1)}
  PART=$(printf '%04d' "$BATCH")
  LOAD_MODE="INTO"
  if [ "${RESET:-0}" = "1" ]; then
    echo ">>> RESET=1: el lote $PART REEMPLAZA el contenido actual de las tablas CrowdStrike"
    LOAD_MODE="OVERWRITE INTO"
  elif [ "${FORCE:-0}" != "1" ]; then
    # Evita duplicar: si ya hay registros que vienen de part-NNNN, el lote ya se cargo
    ya=$(hive_sql --showHeader=false --outputformat=csv2 -e \
      "SELECT COUNT(*) FROM db_consulting.tbl_crowdstrike_incidentes WHERE INPUT__FILE__NAME LIKE '%part-${PART}%';" \
      | tr -dc '0-9')
    if [ "${ya:-0}" != "0" ]; then
      echo "El lote $PART ya esta cargado ($ya incidentes). Genera uno nuevo (make crwd) o usa FORCE=1 / RESET=1." >&2
      exit 1
    fi
  fi
  load_batch "$BATCH" "$LOAD_MODE"
  LOADED="lote $PART"
fi

echo ">>> Validando tablas CrowdStrike"
hive_sql --showHeader=true --outputformat=table -f /opt/cdp/sql/source/21_validate_crowdstrike.sql

if [ "${NO_REFRESH:-0}" != "1" ] && $COMPOSE ps --status running --services 2>/dev/null | grep -q '^impalad$'; then
  echo ">>> Refrescando metadatos en Impala"
  $COMPOSE exec -T impalad impala-shell -i localhost:21050 -q "INVALIDATE METADATA" || true
fi
echo "CRWD: $LOADED cargado(s) en db_consulting."
