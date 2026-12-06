#!/usr/bin/env bash
set -euo pipefail
exec gunicorn --bind 0.0.0.0:8000 --workers 1 --threads 4 --timeout 120 \
  --access-logfile - --error-logfile - 'app:create_app()'
