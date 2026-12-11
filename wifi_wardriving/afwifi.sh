#!/usr/bin/env bash
# Launcher: always uses the system Python that has tkinter/matplotlib/numpy.
cd "$(dirname "$0")" || exit 1
exec /usr/bin/python3 -m afwifi "$@"
