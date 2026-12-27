# Serveur MCP stdio : outil "ping" dont l'inputSchema est {"type":"object"} (sans properties).
import sys, json
for line in sys.stdin:
    msg = json.loads(line)
    if "id" not in msg: continue
    m = msg.get("method")
    if m == "initialize":
        res = {"protocolVersion": msg["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "p", "version": "0"}}
    elif m == "tools/list":
        res = {"tools": [{"name": "ping", "description": "sans argument", "inputSchema": {"type": "object"}}]}
    elif m == "tools/call":
        res = {"content": [{"type": "text", "text": "pong"}]}
    else:
        print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": "unknown"}}), flush=True); continue
    print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": res}), flush=True)
