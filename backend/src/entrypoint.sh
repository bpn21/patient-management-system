#!/bin/sh
set -e

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  flask --app run.py db upgrade
fi

if [ $# -gt 0 ]; then
  exec "$@"
fi

exec gunicorn run:app --bind :5000 --workers 2 --timeout 120
