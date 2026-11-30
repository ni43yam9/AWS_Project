#!/bin/sh
python manage.py migrate --noinput

if [ "$SEED_DEMO_DATA" = "true" ] || [ "$ENV" = "local" ]; then
    python manage.py seed_data
fi

exec gunicorn core.wsgi:application --bind 0.0.0.0:8000
