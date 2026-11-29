#!/bin/bash
# Exercise only synthetic data in the disposable live-firstboot container.
set -euo pipefail
test -f /run/listmonk-disposable-test
test "$(id -u)" = 0
test "$(find /sys/class/net -mindepth 1 -maxdepth 1 -printf '%f\n')" = lo

# Stop the app before the backup and the upstream migration command.
start-stop-daemon --stop --quiet --pidfile /run/listmonk-test.pid \
    --retry TERM/5/KILL/2 --remove-pidfile
runuser -u listmonk -- pg_dump --format=custom \
    --file=/var/lib/listmonk/qa-before-upgrade.dump listmonk
runuser -u listmonk -- /usr/local/bin/listmonk --upgrade --yes \
    --config /etc/listmonk/config.toml
test "$(runuser -u listmonk -- psql -qAt -d listmonk -c \
    "SELECT count(*) FROM lists WHERE name='Synthetic test list'")" = 1

# Restore into a separate database, then use the actual app to read it back.
runuser -u postgres -- createdb -O listmonk listmonk_restore
runuser -u listmonk -- pg_restore --no-owner --dbname=listmonk_restore \
    /var/lib/listmonk/qa-before-upgrade.dump
sed -i 's/^database = "listmonk"$/database = "listmonk_restore"/' /etc/listmonk/config.toml
systemctl start listmonk
for attempt in $(seq 1 30); do
    if curl -kfsS -H 'Host: lists.example.org' https://127.0.0.1/admin/login >/dev/null; then
        break
    fi
    if [ "$attempt" = 30 ]; then
        echo 'Restored Listmonk did not start' >&2
        exit 1
    fi
    sleep 1
done
python3 /work/tests/restored-readback.py
echo 'PASS: same-version migration and separate PostgreSQL restore'
