#!/bin/sh
set -e

# Postgres may still be starting (compose waits for its healthcheck, but RDS etc. may not).
python - <<'PY'
import os, time, psycopg
for attempt in range(30):
    try:
        psycopg.connect(
            host=os.environ.get("POSTGRES_HOST", "localhost"),
            port=os.environ.get("POSTGRES_PORT", "5432"),
            dbname=os.environ.get("POSTGRES_DB", "upskill"),
            user=os.environ.get("POSTGRES_USER", "upskill"),
            password=os.environ.get("POSTGRES_PASSWORD", ""),
            connect_timeout=3,
        ).close()
        break
    except psycopg.OperationalError:
        print(f"waiting for database ({attempt + 1}/30)…", flush=True)
        time.sleep(2)
else:
    raise SystemExit("database not reachable")
PY

python manage.py migrate --noinput

# SEED_ON_START: "if-empty" (default, keeps data across restarts), "always" (reset demo), "never".
case "${SEED_ON_START:-if-empty}" in
  always)   python manage.py seed_demo --dir /seed ;;
  if-empty) python manage.py seed_demo --dir /seed --if-empty ;;
esac

exec "$@"
