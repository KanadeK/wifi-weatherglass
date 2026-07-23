"""Portable wrapper for the packaged current-connection collector."""

import sys

from wifi_weatherglass.cli import main

if __name__ == "__main__":
    raise SystemExit(main(["collect", *sys.argv[1:]]))
