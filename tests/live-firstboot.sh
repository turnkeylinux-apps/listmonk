#!/bin/bash
# Run only in a disposable Debian test container with PostgreSQL, nginx,
# curl and openssl installed. The container caller supplies /work (this repo),
# /input (the verified official archive), /support (libinithooks source), and
# /support/tkl-default (the actual shared nginx default site).
set -euo pipefail
test -f /run/listmonk-disposable-test
test "$(id -u)" = 0

archive=/input/listmonk_6.2.0_linux_amd64.tar.gz
printf '%s  %s\n' ce78c89d8aac0df3ffe0e110b008e7bb5dae13e6ad0c57b43aa7094971e8698e "$archive" | sha256sum -c -
mkdir -p /usr/local/bin /etc/listmonk /var/lib/listmonk /etc/nginx/snippets
tar -xzf "$archive" -C /usr/local/bin listmonk
cp -a /work/overlay/. /

# The disposable container has no systemd. This stub starts the actual binary
# under its service user and allows one intentional failure for retry testing.
cat > /usr/local/bin/systemctl <<'EOF'
#!/bin/bash
set -e
case "$1" in
    enable) exit 0 ;;
    start)
        test ! -e /run/listmonk-fail-start || exit 1
        start-stop-daemon --start --quiet --background --make-pidfile \
            --pidfile /run/listmonk-test.pid --chuid listmonk:listmonk \
            --chdir /var/lib/listmonk --exec /usr/local/bin/listmonk -- \
            --config /etc/listmonk/config.toml
        ;;
    *) exit 1 ;;
esac
EOF
chmod 755 /usr/local/bin/systemctl
rm -f /etc/nginx/sites-enabled/default
cp /support/tkl-default /etc/nginx/sites-available/tkl-default
ln -s /etc/nginx/sites-available/tkl-default /etc/nginx/sites-enabled/tkl-default
# Exercise app configuration after the actual shared default has been enabled.
bash /work/conf.d/main
test ! -e /etc/nginx/sites-enabled/tkl-default
test -L /etc/nginx/sites-enabled/listmonk
service postgresql start
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj '/CN=localhost' \
    -keyout /etc/listmonk/test-key.pem -out /etc/listmonk/test-cert.pem >/dev/null 2>&1
printf 'ssl_certificate /etc/listmonk/test-cert.pem;\nssl_certificate_key /etc/listmonk/test-key.pem;\n' > /etc/nginx/snippets/ssl.conf
nginx -t
nginx
trap 'start-stop-daemon --stop --quiet --pidfile /run/listmonk-test.pid --retry TERM/5/KILL/2 --remove-pidfile 2>/dev/null || true; nginx -s stop 2>/dev/null || true; service postgresql stop >/dev/null 2>&1 || true' EXIT
host='Host: lists.example.org'
test "$(curl -s -H "$host" -o /dev/null -w '%{http_code}' http://127.0.0.1/admin/login)" = 301
test "$(curl -ks -H "$host" -o /dev/null -w '%{http_code}' https://127.0.0.1/admin/login)" = 503

export PYTHONPATH=/support
export INITHOOKS_CACHE=/var/lib/inithooks/cache
setup=/usr/lib/inithooks/bin/listmonk-setup

# A database not created by this setup must be preserved.
runuser -u postgres -- createdb -O listmonk listmonk
runuser -u postgres -- psql -q -d listmonk -c "CREATE TABLE preexisting (value text); INSERT INTO preexisting VALUES ('keep');"
if printf '%s\n' 'test-password-123' | "$setup" --pass-stdin --domain lists.example.org --email admin@example.org; then
    echo 'unexpected acceptance of existing database' >&2
    exit 1
fi
test ! -e /etc/listmonk/ready
test "$(runuser -u postgres -- psql -qAt -d listmonk -c 'SELECT value FROM preexisting')" = keep
runuser -u postgres -- dropdb listmonk

# Reject credentials which upstream would trim before validating on login.
if printf '%s\n' ' leading-password' | "$setup" --pass-stdin --domain lists.example.org --email admin@example.org; then
    echo 'unexpected acceptance of whitespace-padded password' >&2
    exit 1
fi
test ! -e /etc/listmonk/ready
test ! -e /etc/listmonk/setup-in-progress

# Simulate interrupted first installation: only this marked staging database
# may be discarded on retry, with the public endpoint still gated.
touch /etc/listmonk/setup-in-progress
runuser -u postgres -- createdb -O listmonk listmonk_setup
runuser -u postgres -- psql -q -d listmonk_setup -c 'CREATE TABLE settings (key text);'
touch /run/listmonk-fail-start
if printf '%s\n' 'test-password-123' | "$setup" --pass-stdin --domain lists.example.org --email admin@example.org; then
    echo 'unexpected success when service start failed' >&2
    exit 1
fi
test -f /etc/listmonk/ready
test ! -e /etc/listmonk/setup-in-progress
test "$(curl -ks -H "$host" -o /dev/null -w '%{http_code}' https://127.0.0.1/admin/login)" = 502
rm /run/listmonk-fail-start
"$setup" --pass-stdin </dev/null
test "$(runuser -u postgres -- psql -qAt -d listmonk -c "SELECT value #>> '{}' FROM settings WHERE key='app.root_url'")" = https://lists.example.org
test "$(runuser -u postgres -- psql -qAt -d listmonk -c 'SELECT count(*) FROM subscribers')" = 0
test "$(runuser -u postgres -- psql -qAt -d listmonk -c "SELECT value->0->>'host' FROM settings WHERE key='smtp'")" = 127.0.0.1
test "$(runuser -u postgres -- psql -qAt -d listmonk -c "SELECT jsonb_array_length(value::jsonb) FROM settings WHERE key='smtp'")" = 1
test "$(runuser -u postgres -- psql -qAt -d listmonk -c "SELECT value->0->>'port' FROM settings WHERE key='smtp'")" = 25

curl -kfsS -H "$host" https://127.0.0.1/admin/login >/dev/null
if [[ "${LISTMONK_TEST_POSTFIX:-}" == 1 ]]; then
    bash /work/tests/postfix-campaign.sh
else
    python3 /work/tests/campaign-journey.py
fi
if [[ "${LISTMONK_TEST_MAINTENANCE:-}" == 1 ]]; then
    bash /work/tests/maintenance-journey.sh
fi
# Simulate a stopped service after boot while preserving the provisioned DB.
start-stop-daemon --stop --quiet --pidfile /run/listmonk-test.pid --retry TERM/5/KILL/2 --remove-pidfile
"$setup" --pass-stdin </dev/null
curl -kfsS -H "$host" https://127.0.0.1/admin/login >/dev/null
echo 'PASS: shared nginx routing, private gate, database preservation and service retries'
