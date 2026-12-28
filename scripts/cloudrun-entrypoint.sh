#!/bin/sh
set -u

GCS_MOUNT="${GCS_MOUNT_PATH:-/mnt/gcs}"
BACKUP_DIR="${GCS_MOUNT}/backups"
SURREAL_BACKUP="${BACKUP_DIR}/surrealdb.surql"
SQLITE_BACKUP="${BACKUP_DIR}/checkpoints.sqlite"
SURREAL_DATA_DIR="/mydata/mydatabase.db"
SQLITE_FILE="/app/data/sqlite-db/checkpoints.sqlite"
NS="${SURREAL_NAMESPACE:-open_notebook}"
DB="${SURREAL_DATABASE:-open_notebook}"
S_USER="${SURREAL_USER:-root}"
S_PASS="${SURREAL_PASSWORD:-root}"
SYNC_INTERVAL="${BACKUP_INTERVAL_SECONDS:-120}"

log() { echo "[cloudrun-entrypoint] $*"; }

# Ensure persistent GCS folders exist and symlink file-based stores directly
if [ -d "${GCS_MOUNT}" ]; then
    mkdir -p "${BACKUP_DIR}" "${GCS_MOUNT}/uploads" "${GCS_MOUNT}/podcasts" /app/data/sqlite-db /mydata
    for sub in uploads podcasts; do
        target="${GCS_MOUNT}/${sub}"
        link="/app/data/${sub}"
        if [ -d "${link}" ] && [ ! -L "${link}" ]; then
            cp -rn "${link}/." "${target}/" 2>/dev/null || true
            rm -rf "${link}"
        fi
        if [ ! -e "${link}" ]; then
            ln -s "${target}" "${link}"
        fi
    done

    # Restore SQLite LangGraph checkpoints on fresh container filesystem
    if [ -f "${SQLITE_BACKUP}" ] && [ ! -s "${SQLITE_FILE}" ]; then
        log "Restoring LangGraph checkpoints from GCS..."
        cp "${SQLITE_BACKUP}" "${SQLITE_FILE}" || log "WARNING: SQLite restore failed."
    fi

    # Restore SurrealDB from atomic SurrealQL export on fresh container filesystem
    if [ -s "${SURREAL_BACKUP}" ] && [ ! -d "${SURREAL_DATA_DIR}" ]; then
        log "Restoring SurrealDB from GCS backup..."
        surreal start --bind 127.0.0.1:8000 --log warn --user "${S_USER}" --pass "${S_PASS}" "rocksdb:${SURREAL_DATA_DIR}" &
        TMP_SURREAL_PID=$!
        i=0
        while [ "$i" -lt 30 ]; do
            if curl -sf "http://127.0.0.1:8000/health" >/dev/null 2>&1; then
                break
            fi
            i=$((i + 1))
            sleep 1
        done
        if curl -sf -X POST \
            -u "${S_USER}:${S_PASS}" \
            -H "Accept: application/json" \
            -H "NS: ${NS}" \
            -H "DB: ${DB}" \
            --data-binary "@${SURREAL_BACKUP}" \
            "http://127.0.0.1:8000/import" >/dev/null 2>&1; then
            log "SurrealDB restore succeeded."
        else
            log "WARNING: SurrealDB import returned non-zero; continuing with empty DB."
        fi
        kill "${TMP_SURREAL_PID}" 2>/dev/null || true
        wait "${TMP_SURREAL_PID}" 2>/dev/null || true
    fi
fi

do_backup() {
    [ -d "${BACKUP_DIR}" ] || return 0

    # Atomic SurrealDB export
    if curl -sf "http://127.0.0.1:8000/health" >/dev/null 2>&1; then
        if curl -sf \
            -u "${S_USER}:${S_PASS}" \
            -H "Accept: application/octet-stream" \
            -H "NS: ${NS}" \
            -H "DB: ${DB}" \
            "http://127.0.0.1:8000/export" -o /tmp/surrealdb.surql.tmp 2>/dev/null; then
            if [ -s /tmp/surrealdb.surql.tmp ]; then
                cp /tmp/surrealdb.surql.tmp "${SURREAL_BACKUP}.tmp" && \
                    mv "${SURREAL_BACKUP}.tmp" "${SURREAL_BACKUP}" || true
            fi
            rm -f /tmp/surrealdb.surql.tmp
        fi
    fi

    # Crash-consistent SQLite backup
    if [ -s "${SQLITE_FILE}" ] && [ -x /app/.venv/bin/python ]; then
        if /app/.venv/bin/python -c "
import sqlite3
src = sqlite3.connect('${SQLITE_FILE}')
dst = sqlite3.connect('/tmp/checkpoints.sqlite.tmp')
src.backup(dst)
dst.close()
src.close()
" 2>/dev/null; then
            cp /tmp/checkpoints.sqlite.tmp "${SQLITE_BACKUP}.tmp" && \
                mv "${SQLITE_BACKUP}.tmp" "${SQLITE_BACKUP}" || true
            rm -f /tmp/checkpoints.sqlite.tmp
        fi
    fi
}

backup_loop() {
    sleep 45
    while true; do
        do_backup
        sleep "${SYNC_INTERVAL}" &
        SLEEP_PID=$!
        wait "${SLEEP_PID}" 2>/dev/null || true
    done
}

SUP_PID=""
LOOP_PID=""

shutdown() {
    log "Received termination signal; performing final backup..."
    if [ -n "${LOOP_PID}" ]; then
        kill "${LOOP_PID}" 2>/dev/null || true
    fi
    do_backup
    if [ -n "${SUP_PID}" ]; then
        kill -TERM "${SUP_PID}" 2>/dev/null || true
        wait "${SUP_PID}" 2>/dev/null || true
    fi
    exit 0
}

trap shutdown TERM INT

if [ -d "${GCS_MOUNT}" ]; then
    backup_loop &
    LOOP_PID=$!
fi

# Hand off to upstream entrypoint + supervisord as child so trap runs on SIGTERM
/app/scripts/docker-entrypoint.sh /usr/bin/supervisord -c /etc/supervisor/conf.d/supervisord.conf &
SUP_PID=$!
wait "${SUP_PID}"
EXIT_CODE=$?
if [ -n "${LOOP_PID}" ]; then
    kill "${LOOP_PID}" 2>/dev/null || true
fi
exit "${EXIT_CODE}"
