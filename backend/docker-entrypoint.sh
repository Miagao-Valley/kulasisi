#!/usr/bin/env bash
set -e

# Migrate first, so that new code never serves requests on an old database.
# Checks run in CI. They import the whole app, which is slow on small instances.
echo "Running migrations"
python manage.py migrate --noinput --skip-checks

# `exec` replaces this script, so that the container stops when the server does.
if [ "$DJANGO_ENV" = "production" ]; then
    echo "Starting Gunicorn (production)"
    exec gunicorn backend.wsgi:application \
        --bind "0.0.0.0:${PORT:-8000}" \
        --workers "${WEB_CONCURRENCY:-4}"
else
    echo "Starting Django dev server"
    exec python manage.py runserver 0.0.0.0:8000
fi
