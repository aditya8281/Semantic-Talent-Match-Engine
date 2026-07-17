#!/usr/bin/env bash
# Find first available port starting from a given number.
# Usage:  source scripts/find_port.sh; PORT=$(find_free_port 8000)
# Or:     PORT=$(scripts/find_port.sh 8000)

find_free_port() {
    local start="${1:-8000}"
    # ponytail: TOCTOU between bind and server start — acceptable for dev
    python3 -c "
import socket
for port in range($start, $start + 100):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('', port))
            print(port)
            exit(0)
        except OSError:
            continue
exit(1)
"
}

# When run directly, print a free port and exit
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    find_free_port "$@"
fi
