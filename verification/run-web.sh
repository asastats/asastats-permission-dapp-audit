#!/usr/bin/env bash
# The website's tests on a PostgreSQL that exists only while they run. Needs initdb
# (PG_BIN), and a python3 with the frontend's requirements. FRONTEND is the repository.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
FRONTEND=$(cd "${FRONTEND:-$HERE/../../frontend}" && pwd)
PG_BIN=${PG_BIN:-$(ls -d /usr/lib/postgresql/*/bin | tail -1)}
D=$(mktemp -d)
trap '"$PG_BIN/pg_ctl" -D "$D/pg" -m immediate stop > /dev/null 2>&1; rm -rf "$D"' EXIT
"$PG_BIN/initdb" -D "$D/pg" -U tester --auth=trust -E UTF8 --locale=C.UTF-8 > /dev/null
"$PG_BIN/pg_ctl" -D "$D/pg" -l "$D/log" -w -o "-k $D -c listen_addresses= -c fsync=off" start > /dev/null
cat > "$D/audit_settings.py" <<SETTINGS
from config.settings.automated_tests import *  # noqa

DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql", "NAME": "audit", "USER": "tester", "HOST": "$D"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
SECRET_KEY = SECRET_KEY or "only-for-tests-" + "x" * 50
REDIS_HOST, REDIS_PORT_LOCAL, REDIS_AUTH = "127.0.0.1", 1, None  # nothing answers there
SETTINGS
cd "$FRONTEND"
PYTHONDONTWRITEBYTECODE=1 DJANGO_SETTINGS_MODULE=audit_settings PYTHONPATH="$D:website" \
  python3 -m pytest -c pytest.ini -o addopts= --ds=audit_settings --import-mode=importlib \
  -p no:cacheprovider -p no:warnings -v --show-capture=no "$HERE/test_web.py" "$@"
