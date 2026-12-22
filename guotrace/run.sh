#!/bin/sh
set -eu

DATA=/data
mkdir -p "$DATA"
chmod 700 "$DATA"

if [ -f "$DATA/options.json" ]; then
  eval "$(python3 - <<'PY'
import json, shlex
opts = json.load(open('/data/options.json', encoding='utf-8'))
print('GT_ADMIN_CODE=' + shlex.quote(str(opts.get('admin_code') or '')))
print('GT_INTERVAL=' + shlex.quote(str(opts.get('interval') or 30)))
print('GT_BIND_IP=' + shlex.quote(str(opts.get('bind_ip') or '127.0.0.1')))
PY
)"
fi

if [ -n "${GT_ADMIN_CODE:-}" ]; then
  GT_ADMIN_CODE="$GT_ADMIN_CODE" python3 -c 'import hashlib,os; print(hashlib.sha256(os.environ["GT_ADMIN_CODE"].encode()).hexdigest(), end="")' > "$DATA/admin.sha256"
elif [ ! -s "$DATA/admin.sha256" ]; then
  KEY=$(python3 - <<'PY'
import hashlib, secrets
key = secrets.token_urlsafe(24)
with open('/data/admin.sha256', 'w', encoding='utf-8') as f:
    f.write(hashlib.sha256(key.encode()).hexdigest())
print(key)
PY
)
  echo "=================================================================="
  echo "GuoTrace 首次启动：管理访问码（仅显示这一次，请立即保存）"
  echo "  $KEY"
  echo "=================================================================="
  unset KEY
fi

chown -R 12001:12001 "$DATA"

export ADMIN_SHA256="$(cat "$DATA/admin.sha256")"
export BIND_IP="${GT_BIND_IP:-127.0.0.1}"
export PORT="${GT_PORT:-18445}"
export INTERVAL="${GT_INTERVAL:-30}"
export GT_DATA=/data

exec python3 /app/launcher.py
