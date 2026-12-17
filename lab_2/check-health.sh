#!/usr/bin/env bash
set -euo pipefail
for port in 8000 "${AUTH_HOST_PORT:-8001}" 8002 8003 8004 8005 8006; do
  for path in health ready; do
    url="http://127.0.0.1:$port/$path"
    echo "GET $url"
    curl --fail --silent --show-error --max-time 12 --retry 3 --retry-connrefused "$url"
    echo
  done
done
