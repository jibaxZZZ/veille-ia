# usage: python -I body_test.py <limite_octets|none> <taille_corps_octets> <port>
# Sert mcp.http_app(...) avec uvicorn, puis POST /mcp d'une requête initialize JSON-RPC rembourrée à la taille voulue.
import sys, json, threading, time, urllib.request, urllib.error, uvicorn, fastmcp
from fastmcp import FastMCP
lim, size, port = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
print("fastmcp", fastmcp.__version__)
mcp = FastMCP("T")
@mcp.tool
def echo(x: str) -> int: return len(x)
try:
    app = mcp.http_app() if lim == "none" else mcp.http_app(max_request_body_size=int(lim))
except TypeError as e:
    print("http_app(max_request_body_size=…) : TypeError :", e); sys.exit(3)
srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
threading.Thread(target=srv.run, daemon=True).start()
for _ in range(50):
    if srv.started: break
    time.sleep(0.1)
msg = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {},
       "clientInfo": {"name": "veille", "version": "0"}, "_pad": ""}}
base = len(json.dumps(msg)); msg["params"]["_pad"] = "x" * max(0, size - base); body = json.dumps(msg).encode()
req = urllib.request.Request(f"http://127.0.0.1:{port}/mcp", data=body, method="POST",
      headers={"content-type": "application/json", "accept": "application/json, text/event-stream"})
try:
    with urllib.request.urlopen(req, timeout=30) as r: code, txt = r.status, r.read(200).decode(errors="replace")
except urllib.error.HTTPError as e: code, txt = e.code, e.read(200).decode(errors="replace")
except urllib.error.URLError as e:
    # le serveur peut répondre puis fermer avant la fin de l'envoi : relecture via socket brut
    import socket
    s = socket.create_connection(("127.0.0.1", port)); hdr = (f"POST /mcp HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\n"
          f"Accept: application/json, text/event-stream\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n").encode()
    sent_err = None
    try: s.sendall(hdr + body)
    except OSError as se: sent_err = se
    data = b""
    try:
        while chunk := s.recv(4096): data += chunk
    except OSError: pass
    print(f"  (urllib : {e.reason} ; envoi brut : {'erreur ' + str(sent_err) if sent_err else 'complet'})")
    first = data.split(b"\r\n", 1)[0].decode(errors="replace"); code = first; txt = data.split(b"\r\n\r\n", 1)[-1][:120].decode(errors="replace")
print(f"limite={lim} corps={len(body)} octets -> HTTP {code} ; début réponse : {txt[:120]!r}")
srv.should_exit = True; time.sleep(0.5)
