#!/bin/sh
set -e

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  flask --app run.py db upgrade
fi

if [ $# -gt 0 ]; then
  exec "$@"
fi

exec flask --app run.py run --host="${FLASK_RUN_HOST:-127.0.0.1}" --port="${FLASK_RUN_PORT:-5000}"
