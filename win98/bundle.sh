#!/bin/sh
# Fetch the Win98 install bundle on the Linux side and serve it over HTTP.
#
#   ./win98/bundle.sh fetch   download paramiko 1.7.4 and verify checksums
#   ./win98/bundle.sh serve   serve bundle/ and win98/server/ on the LAN
#
# Serve uses ~/venv (created if missing). Win98 downloads with IE5, e.g.
#   http://192.168.1.106:8000/win98_sshd.py
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
BUNDLE="$HERE/../bundle"
VENV="$HOME/venv"
PORT="${PORT:-8000}"
BIND="${BIND:-192.168.1.106}"

# Pinned versions and their sha256 (from PyPI sdists).
PARAMIKO_URL="https://files.pythonhosted.org/packages/source/p/paramiko/paramiko-1.7.4.tar.gz"
PARAMIKO_SHA256="7fb2de6f7b25b6cafe481a5722ce64690f9c039553bbef2c85a55910027b641c"

fetch() {
    mkdir -p "$BUNDLE"
    cd "$BUNDLE"
    if [ ! -f paramiko-1.7.4.tar.gz ]; then
        curl -fL --max-time 300 -o paramiko-1.7.4.tar.gz "$PARAMIKO_URL"
    fi
    echo "$PARAMIKO_SHA256  paramiko-1.7.4.tar.gz" | sha256sum -c -
}

serve() {
    if [ ! -x "$VENV/bin/python" ]; then
        python3 -m venv "$VENV"
    fi
    cp "$HERE/server/win98_sshd.py" "$HERE/server/make_host_key.py" "$HERE/server/win98_compat.py" "$HERE/readme.txt" "$BUNDLE/"
    echo "Serving $BUNDLE on http://$BIND:$PORT/ (Ctrl-C to stop)"
    cd "$BUNDLE"
    exec "$VENV/bin/python" -m http.server "$PORT" --bind "$BIND"
}

case "${1:-}" in
    fetch) fetch ;;
    serve) serve ;;
    *) echo "usage: $0 fetch|serve" >&2; exit 2 ;;
esac
