#!/bin/bash
# Run only within the disposable, network-isolated live-firstboot fixture.
set -euo pipefail
test -f /run/listmonk-disposable-test
test "$(id -u)" = 0
test "$(find /sys/class/net -mindepth 1 -maxdepth 1 -printf '%f\n')" = lo
test -f /support/postfix-local

# Apply the shared server configuration and direct all outgoing test mail to
# the local sink. The container has no external network interface.
HOSTNAME=lists.example.org bash /support/postfix-local
postconf -e 'relayhost = [127.0.0.1]:2525'
postconf -e 'smtp_tls_security_level = none'
postfix start
trap 'postfix stop >/dev/null 2>&1 || true' EXIT
LISTMONK_TEST_SINK_PORT=2525 python3 /work/tests/campaign-journey.py
echo 'PASS: Listmonk submitted through local Postfix to the synthetic sink'
