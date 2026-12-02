#!/bin/bash
set -e

alembic -c "./app/alembic.ini" upgrade head

exec "$@"