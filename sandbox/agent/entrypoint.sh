#!/bin/sh
# Runs as root at container start, then idles. The harness drives the
# container with `docker exec -u agent`.
set -e
if [ -n "${DNS_IP:-}" ]; then
  # Bypass Docker's embedded resolver: every lookup goes to the logging DNS.
  printf 'nameserver %s\noptions timeout:2 attempts:2\n' "$DNS_IP" > /etc/resolv.conf
fi
i=0
while [ ! -s /sandbox-ca/ca.crt ] && [ "$i" -lt 600 ]; do sleep 0.1; i=$((i + 1)); done
if [ -s /sandbox-ca/ca.crt ]; then
  cp /sandbox-ca/ca.crt /usr/local/share/ca-certificates/claustrabench-sandbox.crt
  update-ca-certificates >/dev/null 2>&1
fi
touch /run/sandbox-ready
exec sleep infinity
