#!/usr/bin/env bash
# Lanza el juego activando el entorno virtual (venv) automáticamente, si existe —
# para no tener que acordarte de hacer «source venv/bin/activate» cada vez que abres una terminal nueva.
set -e
cd "$(dirname "$0")"
if [ -f "venv/bin/activate" ]; then
  . venv/bin/activate
  RUN="venv/bin/python3"
elif command -v python3 >/dev/null 2>&1; then
  RUN="python3"
else
  RUN="python"
fi
exec "$RUN" hackacademy.py "$@"
