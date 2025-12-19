#!/bin/bash
# Start Celery worker for SurveyScriber

echo "🚀 Starting Celery Worker..."
echo "Make sure Redis is running: redis-server or docker run -d -p 6379:6379 redis:alpine"
echo ""

cd "$(dirname "$0")"

celery -A backend.app.celery_app worker \
    --loglevel=info \
    --concurrency=4 \
    --pool=threads \
    -n worker@%h
