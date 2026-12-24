#!/usr/bin/env bash
# attacks.py and properties.py against the node started by ./node.sh start.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
export PERMISSION_DAPP="${PERMISSION_DAPP:-$HERE/../../frontend/website/permissiondapp}"
export ALGOD_SERVER=http://localhost ALGOD_PORT=4111 KMD_PORT=4112 PYTHONDONTWRITEBYTECODE=1
ALGOD_TOKEN=$(printf 'a%.0s' {1..64}); export ALGOD_TOKEN KMD_TOKEN="$ALGOD_TOKEN"
export PYTHONPATH="$PERMISSION_DAPP/dapp"  # its modules import each other by bare name
cd "$HERE"
if [ $# -eq 0 ]; then set -- attacks.py properties.py; fi
exec env -u DJANGO_SETTINGS_MODULE python3 -m pytest -p no:django -p no:cacheprovider \
  -c /dev/null --rootdir "$HERE" -v "$@"
