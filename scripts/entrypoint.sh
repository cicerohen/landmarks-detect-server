#!/bin/sh

# Start Gunicorn
echo "Starting Gunicorn..."

ARGS=""
if [ "$FLASK_ENV" = "development" ]; then
    ARGS="--reload"
fi

gunicorn --bind 0.0.0.0:9000 \
    --workers 4 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile - \
    --log-level info \
    --capture-output \
    $ARGS \
    "run:app"