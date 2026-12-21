#!/usr/bin/env bash
# Make an encrypted logical backup of the dedicated Backstage database.
# A scheduler must provide secret environment variables and a persistent private output directory.
set -Eeuo pipefail
umask 077

: "${PGHOST:?Set the dedicated Neon direct database hostname}"
: "${PGUSER:?Set the dedicated Neon database role}"
: "${BACKSTAGE_EXPECTED_PGHOST:?Set the verified dedicated project endpoint hostname}"
: "${PGPASSWORD:?Inject password through the host secret manager}"
: "${BACKUP_AGE_RECIPIENT:?Set an age public encryption recipient}"
: "${BACKUP_DIR:?Set a private persistent backup directory}"
export PGHOST PGUSER PGPASSWORD
export PGDATABASE="${PGDATABASE:-backstage}"
export PGPORT="${PGPORT:-5432}"
# This job must never connect to a user's other GolfDB+ data stores.
[[ "$PGDATABASE" == backstage ]] || { printf '%s\n' 'Refusing to back up any database other than backstage' >&2; exit 2; }
[[ "$PGHOST" == "$BACKSTAGE_EXPECTED_PGHOST" && "$PGHOST" == *.neon.tech && "$PGHOST" != *-pooler.* ]] || { printf '%s\n' 'Use the direct Neon hostname, not the pooler or another host' >&2; exit 2; }
export PGSSLMODE=verify-full
# PostgreSQL 17 supports the system trust store with verify-full.
export PGSSLROOTCERT="${PGSSLROOTCERT:-system}"
export PGCONNECT_TIMEOUT=15
for tool in pg_dump age sha256sum mktemp; do
  command -v "$tool" >/dev/null || { printf 'Required executable unavailable: %s\n' "$tool" >&2; exit 127; }
done
[[ -d "$BACKUP_DIR" && -w "$BACKUP_DIR" ]] || { printf '%s\n' 'Private persistent backup directory is unavailable' >&2; exit 2; }

stamp=$(date -u +%Y%m%dT%H%M%SZ)
# Keep the temporary and final encrypted files on the same filesystem for atomic publication.
tmp=$(mktemp "${BACKUP_DIR%/}/.backstage-${stamp}.XXXXXX")
trap 'rm -f -- "$tmp"' EXIT
name=${tmp##*/}
final="${tmp%/*}/${name#.}.dump.age"
# Stream directly into encryption. No unencrypted dump or credentials are written to disk.
pg_dump --no-password --format=custom | age --encrypt --recipient "$BACKUP_AGE_RECIPIENT" > "$tmp"
[[ -s "$tmp" ]] || { printf '%s\n' 'Encrypted backup is empty' >&2; exit 1; }
# Atomic rename only after both the dump and encryption succeed.
mv -- "$tmp" "$final"
(cd "$BACKUP_DIR" && sha256sum -- "${final##*/}" > "${final##*/}.sha256")
printf 'Backup completed: %s\n' "${final##*/}"
