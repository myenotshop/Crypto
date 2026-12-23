#!/bin/sh
set -eu
umask 077
: "${1:?database path required}"
cdpath=$(dirname "$0")
exec flock -n -E 73 "$1.lock" node "$cdpath/pilot.mjs" "$@"
