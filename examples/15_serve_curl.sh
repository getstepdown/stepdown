#!/bin/sh
# Query the local sidecar prepared by 14_serve.py; fake teacher, $0, <1s normally.
# Requires a server listening on 127.0.0.1:8080.
set -eu
curl --fail-with-body --silent --show-error --max-time 5 \
  http://127.0.0.1:8080/route \
  --header 'Content-Type: application/json' \
  --data '{"input":"refund ticket please"}'
printf '\n'
