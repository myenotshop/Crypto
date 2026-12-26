#!/bin/bash
set -euo pipefail
cd /opt/enot-flow
test "$(uname -m)" = x86_64
test ! -e /var/lib/enot-flow
! id enot-flow >/dev/null 2>&1 || exit 1
for unit in enot-*.service enot-*.timer; do test ! -e "/etc/systemd/system/$unit"; done
umask 022
release=node-v24.24.0-linux-x64
curl --proto '=https' --proto-redir '=https' -fsSL --max-time 120 "https://nodejs.org/dist/v24.24.0/$release.tar.gz" -o node.tar.gz
echo 'dde10a3a9dc4b3a942ecd0aef322dd9ed3ad869eebe7988cfba8101efd6ea937  node.tar.gz' | sha256sum -c -
tar xzf node.tar.gz --strip-components=2 --no-same-owner "$release/bin/node"
unlink node.tar.gz
chmod 755 node
chmod 644 *.mjs *.py enot-*.service enot-*.timer
runuser -u nobody -- ./node --test test.mjs
runuser -u nobody -- ./node --check pilot.mjs
systemd-analyze verify ./enot-*.service ./enot-*.timer
useradd --system --no-create-home --home-dir /var/lib/enot-flow --shell /usr/sbin/nologin enot-flow
install -m 644 enot-*.service enot-*.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now enot-flow.service
sleep 4
systemctl is-active enot-flow
systemctl show enot-flow -p StatusText -p NRestarts
