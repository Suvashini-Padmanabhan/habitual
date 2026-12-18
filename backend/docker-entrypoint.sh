#!/bin/sh
# Apply database migrations, then hand over to the server process (PID 1 for clean shutdown).
set -e
echo "Running database migrations…"
alembic upgrade head
exec "$@"
