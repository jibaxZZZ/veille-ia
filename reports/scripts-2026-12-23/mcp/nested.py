# usage: nested.py <port> <profondeurs...> : envoie tools/call avec x = [[[...1...]]] imbriqué N fois (requête 2026-07-28)
import sys, json, urllib.request
port = sys.argv[1]
H = {"content-type": "application/json", "accept": "application/json, text/event-stream",
     "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": "tools/call", "Mcp-Name": "profondeur"}
META = '"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}'
def post(body):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/mcp", data=body.encode(), headers=H, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return r.status, r.read().decode()
    except urllib.error.HTTPError as e: return e.code, e.read().decode()
    except Exception as e: return "EXC", repr(e)
for a in sys.argv[2:]:
    if a == "malforme":   # JSON cassé en fin de corps : l'id est-il retrouvé dans l'erreur ?
        body = '{"jsonrpc":"2.0","id":42,"method":"tools/call","params":{"name":"profondeur","arguments":{"x":[1]},' + META + '}'
    else:
        n = int(a)
        body = '{"jsonrpc":"2.0","id":%d,"method":"tools/call","params":{"name":"profondeur","arguments":{"x":%s1%s},%s}}' % (n, "[" * n, "]" * n, META)
    st, txt = post(body)
    print(f"cas={a} HTTP={st} réponse={txt[:160]}")
