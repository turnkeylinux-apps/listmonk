#!/bin/bash
# Run only in a fresh disposable sandbox as root. Uses synthetic secrets.
set -euo pipefail
[[ ${LISTMONK_DISPOSABLE_QA:-} == 1 && $(id -u) == 0 ]] || exit 1
root=$(cd "$(dirname "$0")/.." && pwd)
for path in /usr/local/bin/psql /usr/local/bin/listmonk /etc/listmonk /var/lib/listmonk /tmp/listmonk-qa-probe; do
    [[ ! -e "$path" ]] || { echo "Fixture path already exists: $path" >&2; exit 1; }
done
for user in postgres listmonk; do
    ! getent passwd "$user" >/dev/null || { echo "Fixture user already exists: $user" >&2; exit 1; }
done
work=$(mktemp -d /tmp/listmonk-privilege-XXXXXX)
cleanup() {
    userdel listmonk >/dev/null 2>&1 || true
    userdel postgres >/dev/null 2>&1 || true
    rm -f /usr/local/bin/psql /usr/local/bin/listmonk
    rm -rf /etc/listmonk /var/lib/listmonk /tmp/listmonk-qa-probe "$work"
}
trap cleanup EXIT
useradd --system --user-group --no-create-home --home-dir /var/lib/postgresql postgres
useradd --system --user-group --no-create-home --home-dir /var/lib/listmonk listmonk
mkdir -m 0755 /etc/listmonk /var/lib/listmonk "$work/bin"
chmod 0755 "$work"
mkdir -m 0777 /tmp/listmonk-qa-probe
cp "$root/overlay/usr/lib/inithooks/bin/listmonk-setup" "$work/bin/listmonk-setup"
sed "s|/etc/default/inithooks|$work/defaults|" \
    "$root/overlay/usr/lib/inithooks/firstboot.d/40listmonk" > "$work/hook"
printf 'INITHOOKS_CONF=%q\nINITHOOKS_PATH=%q\n' "$work/config" "$work" > "$work/defaults"
cat > "$work/config" <<'EOF'
export ROOT_PASS=root_sentinel DB_PASS=db_sentinel HUB_APIKEY=hub_sentinel
export APP_PASS=SyntheticOwner42 APP_DOMAIN=news.example.test APP_EMAIL=admin@example.test
EOF
cat > /usr/local/bin/psql <<'EOF'
#!/usr/bin/python3
import os, pwd, sys
for name in ('ROOT_PASS', 'DB_PASS', 'HUB_APIKEY'):
    if name in os.environ:
        sys.exit('unexpected provisioning variable in postgres process')
if os.geteuid() != pwd.getpwnam('postgres').pw_uid:
    sys.exit('postgres process has wrong identity')
with open('/tmp/listmonk-qa-probe/psql', 'a') as output:
    output.write('safe\n')
sys.stdin.read()
EOF
cat > /usr/local/bin/listmonk <<'EOF'
#!/usr/bin/python3
import os, pwd, sys
for name in ('ROOT_PASS', 'DB_PASS', 'HUB_APIKEY'):
    if name in os.environ:
        sys.exit('unexpected provisioning variable in listmonk process')
if (os.geteuid() != pwd.getpwnam('listmonk').pw_uid or
        os.environ.get('LISTMONK_ADMIN_PASSWORD') != 'SyntheticOwner42' or
        os.environ.get('LISTMONK_db__database') != 'listmonk_setup'):
    sys.exit('listmonk process has wrong identity or setup values')
with open('/tmp/listmonk-qa-probe/listmonk', 'w') as output:
    output.write('safe\n')
sys.exit(7)  # Stop before any real application or database changes.
EOF
chmod 0755 /usr/local/bin/psql /usr/local/bin/listmonk
if bash "$work/hook" > "$work/output" 2>&1; then
    echo 'Fixture installer unexpectedly succeeded' >&2
    exit 1
fi
[[ $(wc -l < /tmp/listmonk-qa-probe/psql) -ge 3 ]]
[[ $(cat /tmp/listmonk-qa-probe/listmonk) == safe ]]
grep -q 'Listmonk setup failed' "$work/output"
echo ACTUAL_HOOK_PSQL_AND_LISTMONK_ENVIRONMENT=PASS
