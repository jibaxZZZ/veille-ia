# Serveur MCP stdio minimal : un outil "echo" typé qui renvoie les arguments reçus tels quels (JSON) et les journalise.
import sys, json
log = open(sys.argv[1], "a")
SCHEMA = {"type": "object", "properties": {
    "count": {"type": "integer"}, "enabled": {"type": "boolean"},
    "limit": {"type": ["number", "null"]}, "name": {"type": "string"}}}
for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg:
        continue
    m = msg.get("method")
    if m == "initialize":
        res = {"protocolVersion": msg["params"]["protocolVersion"], "capabilities": {"tools": {}},
               "serverInfo": {"name": "echo", "version": "0"}}
    elif m == "tools/list":
        res = {"tools": [{"name": "echo", "description": "renvoie les arguments", "inputSchema": SCHEMA}]}
    elif m == "tools/call":
        args = msg["params"].get("arguments", {})
        log.write(json.dumps(args) + "\n"); log.flush()
        res = {"content": [{"type": "text", "text": "RECU " + json.dumps(args)}]}
    elif m == "ping":
        res = {}
    else:
        print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": "unknown"}}), flush=True); continue
    print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": res}), flush=True)
