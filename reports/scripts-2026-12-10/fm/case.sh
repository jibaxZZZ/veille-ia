#!/bin/bash
# usage: [AUTH=1] [BACKHDR=1] case.sh <version> [jeton_client] ; backend 18993, proxy 18994.
D=/tmp/veille-work-2026-12-10/fm; v=$1; tok=$2; PY=$D/venv-$v/bin/python
env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-10/fm $PY -I $D/scripts/backend.py 18993 & b=$!
env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-10/fm AUTH=$AUTH BACKHDR=$BACKHDR $PY -I $D/scripts/proxy.py 18994 http://127.0.0.1:18993/mcp & p=$!
sleep 4
echo "fastmcp $($PY -I -c 'import fastmcp;print(fastmcp.__version__)') AUTH=${AUTH:-0} BACKHDR=${BACKHDR:-0}"
timeout 60 env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-10/fm $PY -I $D/scripts/client.py http://127.0.0.1:18994/mcp "$tok" 2>&1 | tail -5
kill $b $p; wait 2>/dev/null
