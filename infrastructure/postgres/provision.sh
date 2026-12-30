#!/usr/bin/env bash
set -euo pipefail
umask 077

# Each service mounts only its own password volume, read-only.
for dir in /app-secret /migration-secret; do
  if [[ ! -s "$dir/DB_PASSWORD" ]]; then
    head -c 36 /dev/urandom | base64 > "$dir/new"
    chown 10001:10001 "$dir/new"
    mv "$dir/new" "$dir/DB_PASSWORD"
  fi
done

for key in S3_ACCESS S3_SECRET; do
  if [[ ! -s "/storage-secret/$key" ]]; then
    head -c 36 /dev/urandom | base64 | tr '+/' 'ab' > /storage-secret/new
    chown 10001:10001 /storage-secret/new
    mv /storage-secret/new "/storage-secret/$key"
  fi
done

export PGPASSWORD="$(cat /credentials/password)"
export APP_SECRET="$(cat /app-secret/DB_PASSWORD)"
export MIGRATION_SECRET="$(cat /migration-secret/DB_PASSWORD)"
psql -X -v ON_ERROR_STOP=1 <<'SQL'
\getenv app_secret APP_SECRET
\getenv migration_secret MIGRATION_SECRET
BEGIN;
SELECT 'CREATE ROLE kanban_app' WHERE NOT EXISTS (
  SELECT FROM pg_roles WHERE rolname = 'kanban_app'
) \gexec
SELECT 'CREATE ROLE kanban_migrator' WHERE NOT EXISTS (
  SELECT FROM pg_roles WHERE rolname = 'kanban_migrator'
) \gexec
ALTER ROLE kanban_app LOGIN PASSWORD :'app_secret';
ALTER ROLE kanban_migrator LOGIN PASSWORD :'migration_secret';
CREATE SCHEMA IF NOT EXISTS kanban AUTHORIZATION kanban_migrator;
ALTER ROLE kanban_app SET search_path = kanban;
ALTER ROLE kanban_migrator SET search_path = kanban;
COMMIT;
SQL
