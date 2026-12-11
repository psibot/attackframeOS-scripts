#!/usr/bin/env bash
# Launcher: always uses the system Python that has SoapySDR/numpy/matplotlib.
cd "$(dirname "$0")" || exit 1
exec /usr/bin/python3 -m sdrcal "$@"
