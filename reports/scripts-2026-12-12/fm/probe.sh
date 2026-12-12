#!/bin/bash
# usage: [GUARD=..] [ALLOWED=..] [APP=1] [FASTMCP_HTTP_ALLOWED_HOSTS=..] probe.sh <version> <bind_host> ; lance srv.py puis envoie un initialize MCP
# avec différents Host/Origin ; affiche le code HTTP de chaque requête.
W=/tmp/veille-work-2026-12-12/fm; v=$1; b=$2; port=18995
env -i PATH=/usr/bin:/bin HOME=$W GUARD=$GUARD ALLOWED=$ALLOWED APP=$APP ${FASTMCP_HTTP_ALLOWED_HOSTS:+FASTMCP_HTTP_ALLOWED_HOSTS=$FASTMCP_HTTP_ALLOWED_HOSTS} \
  $W/v$v/bin/python -I $W/scripts/srv.py $b $port > $W/logs/srv-$v-$$.log 2>&1 & sp=$!
for i in $(seq 1 40); do curl -s -o /dev/null http://127.0.0.1:$port/ && break; sleep 0.25; done
INIT='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"veille","version":"0"}}}'
p() { printf '%-55s -> %s\n' "$1" "$(curl -s -o /dev/null -w '%{http_code}' --noproxy '*' -X POST http://127.0.0.1:$port/mcp -H 'content-type: application/json' -H 'accept: application/json, text/event-stream' "${@:2}" -d "$INIT")"; }
p "Host 127.0.0.1:$port (normal)"
p "Host localhost:$port" -H "Host: localhost:$port"
p "Host evil.example" -H "Host: evil.example"
p "Host abc.ngrok.app" -H "Host: abc.ngrok.app"
p "Origin http://evil.example" -H "Origin: http://evil.example"
p "Origin http://localhost:$port" -H "Origin: http://localhost:$port"
p "Host 127.0.0.1.evil.example" -H "Host: 127.0.0.1.evil.example"
p "Host [::1]:$port" -H "Host: [::1]:$port"
kill $sp; wait $sp 2>/dev/null
echo "--- journal serveur (lignes Host/421/allow, 5 max):"; grep -iE "host|421|allow|error" $W/logs/srv-$v-$$.log | cut -c1-220 | head -5
