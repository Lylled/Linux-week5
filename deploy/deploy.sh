#!/bin/bash
set -euo pipefail

SHA="${1:-}"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "Invalid SHA"; exit 1; }

SRC=/home/deploy/release
APP=/opt/viikko5/app
VENV=/opt/viikko5/venv
SNIPPET=/etc/nginx/snippets/viikko5.conf

echo "== Copying code"
rsync -a --delete --exclude .git --exclude .github --exclude tests "$SRC"/ "$APP"/
echo "$SHA" > "$APP/REVISION"
chown -R root:root "$APP"
chmod -R go-w "$APP"

echo "== Installing dependencies"
[ -x "$VENV/bin/python" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install -q -r "$APP/requirements.txt"

echo "== Database schema"
mariadb viikko5 < "$APP/deploy/schema.sql"

echo "== Nginx"
cp "$SNIPPET" /tmp/viikko5.conf.bak 2>/dev/null || true
install -m 644 "$APP/deploy/nginx/viikko5.conf" "$SNIPPET"
if ! nginx -t; then
    echo "Nginx test failed, restoring previous snippet"
    cp /tmp/viikko5.conf.bak "$SNIPPET"
    exit 1
fi
systemctl reload nginx

echo "== Systemd"
install -m 644 "$APP/deploy/systemd/viikko5.service" /etc/systemd/system/viikko5.service
systemctl daemon-reload
systemctl enable viikko5
systemctl restart viikko5

echo "== Health check"
for i in $(seq 1 15); do
    if curl -fsS http://127.0.0.1:8005/health | grep -q "$SHA"; then
        echo "OK: $SHA is running"
        exit 0
    fi
    sleep 2
done
echo "Health check failed"
exit 1