#!/bin/sh
# Double-click to start Mempool Explorer (macOS). The browser opens by itself.
cd "$(dirname "$0")" && exec python3 mempool_explorer.py
