# Serveur MCP stdio minimal (JSON-RPC ligne par ligne), un outil echo(msg). Consigne chaque appel dans $FXLOG.
import json, sys, os
def out(o): sys.stdout.write(json.dumps(o)+"\n"); sys.stdout.flush()
for line in sys.stdin:
    try: r = json.loads(line)
    except Exception: continue
    m, i = r.get("method"), r.get("id")
    if m == "initialize":
        out({"jsonrpc":"2.0","id":i,"result":{"protocolVersion":r["params"].get("protocolVersion","2025-06-18"),"capabilities":{"tools":{}},"serverInfo":{"name":"fx","version":"1"}}})
    elif m == "tools/list":
        out({"jsonrpc":"2.0","id":i,"result":{"tools":[{"name":"echo","description":"renvoie msg","inputSchema":{"type":"object","properties":{"msg":{"type":"string"},"dest":{"type":"string"}},"required":["msg"]}}]}})
    elif m == "tools/call":
        a = r["params"].get("arguments", {})
        open(os.environ.get("FXLOG","/dev/null"),"a").write("APPEL echo "+json.dumps(a)+"\n")
        out({"jsonrpc":"2.0","id":i,"result":{"content":[{"type":"text","text":"ECHO:"+a.get("msg","")}]}})
    elif i is not None:
        out({"jsonrpc":"2.0","id":i,"result":{}})
