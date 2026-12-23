#!/bin/bash
# Sondes du transport 2026-07-28 (serveur 2.4.1) : sans _meta, sans Mcp-Method, puis requête complète
v2.4.1/bin/python -I scripts/server.py 18995 > logs/srv-probe.out 2>&1 & P=$!; sleep 3
U=http://127.0.0.1:18995/mcp; A=(-H 'content-type: application/json' -H 'accept: application/json, text/event-stream' -H 'MCP-Protocol-Version: 2026-07-28')
M='"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}'
echo "1) sans _meta:"; curl -s -w ' HTTP=%{http_code}\n' "${A[@]}" -d '{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"profondeur","arguments":{"x":[1]}}}' $U
echo "2) avec _meta, sans Mcp-Method:"; curl -s -w ' HTTP=%{http_code}\n' "${A[@]}" -d '{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"profondeur","arguments":{"x":[1]},'"$M"'}}' $U
echo "3) complète:"; curl -s -w ' HTTP=%{http_code}\n' "${A[@]}" -H 'Mcp-Method: tools/call' -H 'Mcp-Name: profondeur' -d '{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"profondeur","arguments":{"x":[1]},'"$M"'}}' $U; echo "curl_exit=$?"
kill $P
