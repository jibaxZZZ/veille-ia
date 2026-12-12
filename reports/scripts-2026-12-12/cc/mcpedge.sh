#!/bin/bash
# usage: mcpedge.sh <version> ; cas limites : noms non évidents, secret dans l'URL, sortie de mcp list.
W=/tmp/veille-work-2026-12-12/cc; v=$1; H=$W/home-edge-$v; rm -rf $H; mkdir -p $H; P=$W/proj/mcp; cd $P
C="env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H $W/v$v/node_modules/.bin/claude"
$C mcp add -s user edge -e GITHUB_PAT=factice-EEE555 -e OPENAI_KEY=factice-FFF666 -e FOO=factice-GGG777 -e AWS_SECRET_ACCESS_KEY=factice-HHH888 -- /bin/true >/dev/null 2>&1; echo "add stdio exit=$?"
$C mcp add -s user -t http urlq "http://127.0.0.1:9/mcp?api_key=factice-III999" -H "Cookie: session=factice-JJJ000" -H "X-Custom-Token: factice-KKK111" >/dev/null 2>&1; echo "add http exit=$?"
echo "--- mcp get edge:"; $C mcp get edge 2>&1 | grep -E '=' ; echo "--- mcp get urlq:"; $C mcp get urlq 2>&1 | grep -E 'URL|:.*factice|REDACTED'
echo "--- mcp list (lignes avec factice):"; timeout 60 $C mcp list 2>&1 | grep -oE '[a-z]+:.{0,60}factice-[A-Z0-9]+' ; echo "list_exit=${PIPESTATUS[0]}"
