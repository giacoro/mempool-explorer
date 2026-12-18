#!/bin/sh
# Start Mempool Explorer (Linux). The browser opens by itself.
cd "$(dirname "$0")" && exec python3 mempool_explorer.py "$@"
