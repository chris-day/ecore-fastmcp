#!/usr/bin/env ksh
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"
"$root/.venv/bin/python" -m pytest "$@"
