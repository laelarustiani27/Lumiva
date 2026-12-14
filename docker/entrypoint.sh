#!/bin/sh
set -eu

# Wait for MySQL before running migrations (compose already waits for the
# healthcheck, this also covers external databases and slow first boots).
if [ "${DB_ENGINE:-sqlite}" = "mysql" ]; then
  DB_HOST="${DB_HOST:-db}"
  DB_PORT="${DB_PORT:-3306}"
  echo "Menunggu database ${DB_HOST}:${DB_PORT} ..."
  python - "$DB_HOST" "$DB_PORT" <<'PY'
import socket
import sys
import time

host = sys.argv[1]
port = int(sys.argv[2])
for attempt in range(1, 61):
    try:
        with socket.create_connection((host, port), timeout=2):
            print(f"Database siap setelah {attempt} percobaan.")
            break
    except OSError:
        time.sleep(2)
else:
    sys.exit(f"Database {host}:{port} tidak dapat dijangkau.")
PY
fi

python manage.py migrate --noinput
python manage.py collectstatic --noinput

if [ "${SEED_DEMO:-0}" = "1" ]; then
  echo "Menyiapkan akun demo ..."
  python manage.py seed_demo
fi

exec "$@"
