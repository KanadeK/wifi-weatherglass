#!/usr/bin/env sh
set -eu

wifi_weatherglass_python="${WIFI_WEATHERGLASS_PYTHON:-python3}"
exec "$wifi_weatherglass_python" -m wifi_weatherglass.cli collect "$@"
