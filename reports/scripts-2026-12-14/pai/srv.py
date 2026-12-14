# Serveur MCP stdio minimal : journalise chaque methode recue dans $1, un outil "echo".
import sys, json
log = open(sys.argv[1], "a"); MODE = sys.argv[2] if len(sys.argv) > 2 else "notfound"
log.write("SPAWN\n"); log.flush()
for line in sys.stdin:
    try: msg = json.loads(line)
    except Exception: continue
    m = msg.get("method"); log.write(f"RECV {m}\n"); log.flush()
    if "id" not in msg: continue
    if m == "initialize":
        res = {"protocolVersion": msg["params"].get("protocolVersion","2025-06-18"), "capabilities": {"tools": {}, "logging": {}}, "serverInfo": {"name":"srv-test","version":"0.0.1"}}
    elif m == "logging/setLevel" and MODE == "ok":
        res = {}
    elif m == "logging/setLevel" and MODE == "internal":
        print(json.dumps({"jsonrpc":"2.0","id":msg["id"],"error":{"code":-32603,"message":"boom interne"}}), flush=True); continue
    elif m == "tools/list":
        res = {"tools": [{"name":"echo","description":"echo","inputSchema":{"type":"object","properties":{"t":{"type":"string"}}}}]}
    elif m == "tools/call":
        res = {"content":[{"type":"text","text":"echo:" + str(msg["params"].get("arguments",{}).get("t"))}]}
    else:
        print(json.dumps({"jsonrpc":"2.0","id":msg["id"],"error":{"code":-32601,"message":"Method not found"}}), flush=True); continue
    print(json.dumps({"jsonrpc":"2.0","id":msg["id"],"result":res}), flush=True)
