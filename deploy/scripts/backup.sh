#!/usr/bin/env sh
# Local backup for the single-node stack. Copies stay on the same disk unless
# data/backups is synced elsewhere later; this only protects against logical
# errors and accidental deletion, not disk failure.
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)"
cd "$ROOT"

COMPOSE="docker compose --env-file .env -f deploy/compose/compose.yaml"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="$ROOT/data/backups/$STAMP"
mkdir -p "$DEST"

echo "Backing up PostgreSQL to $DEST/postgres.dump"
$COMPOSE exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$DEST/postgres.dump"

echo "Copying local object/audit data to $DEST/data"
mkdir -p "$DEST/data"
$COMPOSE cp api:/data/. "$DEST/data/"

(cd "$DEST" && sha256sum postgres.dump > SHA256SUMS)
echo "Backup complete: $DEST"
echo "Reminder: data/backups is on the same SSD as the live data. Copy it to external storage when available."
