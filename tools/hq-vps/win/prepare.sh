#!/bin/bash
# This entire script runs on the user's VPS, in a private temporary directory.
set -eu
umask 077
export PATH=/usr/local/bin:/usr/bin:/bin
if [ "$(uname -s)" != Linux ] || [ "$(uname -m)" != x86_64 ]; then
  echo "UNSUPPORTED_OS: expected Linux x86_64" >&2; exit 3
fi
for tool in tar sha256sum flock timeout mktemp; do
  command -v "$tool" >/dev/null || { echo "MISSING: $tool" >&2; exit 3; }
done
if [ "$(id -u)" = 0 ]; then
  echo 'PRIVILEGED_SESSION_REFUSED' >&2
  exit 3
fi
work=$(mktemp -d /tmp/enot-test.XXXXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
export HOME="$work"
echo '1/4   Checking Linux and Node.js ...' >&2
if [ "$(node --version 2>/dev/null || true)" != v24.24.0 ]; then
  release=node-v24.24.0-linux-x64
  url="https://nodejs.org/dist/v24.24.0/$release.tar.gz"
  if command -v curl >/dev/null; then
    curl --proto '=https' --proto-redir '=https' -fsSL --max-time 120 "$url" -o node.tar.gz
  elif command -v wget >/dev/null; then
    timeout 120 wget --https-only -q -O node.tar.gz "$url"
  else
    echo "MISSING: curl or wget" >&2; exit 3
  fi
  echo 'dde10a3a9dc4b3a942ecd0aef322dd9ed3ad869eebe7988cfba8101efd6ea937  node.tar.gz' | sha256sum -c - >&2
  tar xzf node.tar.gz --strip-components=2 "$release/bin/node"
  export PATH="$work:$PATH"
fi
test "$(node -v)" = v24.24.0
