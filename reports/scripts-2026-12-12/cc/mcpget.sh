#!/bin/bash
# usage: mcpget.sh <version> ; HOME isolé, ajoute 2 serveurs MCP factices (http avec en-têtes, stdio avec env) puis claude mcp get / list.
W=/tmp/veille-work-2026-12-12/cc; v=$1; H=$W/home-mcp-$v; rm -rf $H; mkdir -p $H; P=$W/proj/mcp; mkdir -p $P; cd $P
C="env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H $W/v$v/node_modules/.bin/claude"
$C mcp add -s user -t http web http://127.0.0.1:9/mcp -H "Authorization: Bearer factice-AAA111" -H "X-Api-Key: factice-BBB222" -H "X-Trace-Id: visible-trace-42" >/dev/null 2>&1; echo "add http exit=$?"
$C mcp add -s user locale -e API_TOKEN=factice-CCC333 -e DB_PASSWORD=factice-DDD444 -e LOG_LEVEL=debug -- /bin/true >/dev/null 2>&1; echo "add stdio exit=$?"
echo "--- mcp get web:"; $C mcp get web 2>&1 | grep -vE '^\s*$|To remove|Status|Failed|connect'; echo "get_exit=${PIPESTATUS[0]}"
echo "--- mcp get locale:"; $C mcp get locale 2>&1 | grep -vE '^\s*$|To remove|Status|Failed|connect'; echo "get_exit=${PIPESTATUS[0]}"
echo "--- secrets factices en clair dans get: $( ($C mcp get web; $C mcp get locale) 2>&1 | grep -oE 'factice-[A-Z0-9]+' | sort -u | tr '\n' ' ')"
echo "--- secrets intacts dans ~/.claude.json: $(grep -oE 'factice-[A-Z0-9]+' $H/.claude.json | sort -u | tr '\n' ' ')"
