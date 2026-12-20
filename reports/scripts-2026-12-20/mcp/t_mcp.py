# usage: python -I t_mcp.py <port> [validate_host_off] — serveur MCP Streamable HTTP local + requêtes brutes (en-têtes Host/Origin forgés)
import sys, threading, time, socket, json, logging
from importlib.metadata import version
import uvicorn
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
logging.disable(logging.WARNING)
P = int(sys.argv[1]); extra = {}
if len(sys.argv) > 2:
    extra = {"validate_host": False}
try:
    ts = TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=["127.0.0.1:*", "localhost:*"], allowed_origins=["http://127.0.0.1:*", "moz-extension://*", "http://*"], **extra)
    print("mcp", version("mcp"), "réglages acceptés", extra or "")
except Exception as e:
    print("mcp", version("mcp"), "réglages refusés :", type(e).__name__, str(e).splitlines()[0]); sys.exit(0)
srv = MCPServer("t")
@srv.tool()
def ping() -> str: return "pong"
app = srv.streamable_http_app(json_response=True, stateless_http=True, transport_security=ts)
th = threading.Thread(target=lambda: uvicorn.run(app, host="127.0.0.1", port=P, log_level="error"), daemon=True); th.start()
for _ in range(50):
    try: socket.create_connection(("127.0.0.1", P), 0.2).close(); break
    except OSError: time.sleep(0.1)
body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "c", "version": "1"}}}).encode()
def req(label, headers):
    raw = b"POST /mcp HTTP/1.1\r\n" + b"".join(f"{k}: {v}\r\n".encode() for k, v in headers) + b"Content-Type: application/json\r\nAccept: application/json, text/event-stream\r\n" + f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n".encode() + body
    s = socket.create_connection(("127.0.0.1", P), 5); s.sendall(raw); data = b""
    while True:
        c = s.recv(65536)
        if not c: break
        data += c
    s.close()
    print(f"  {label:44} -> {data.split(b'\r\n',1)[0].decode()}")
H = f"127.0.0.1:{P}"
req("Host normal", [("Host", H)])
req("Host evil.com", [("Host", "evil.com")])
req("Host 127.0.0.1:1.evil.com (port non numérique)", [("Host", "127.0.0.1:1.evil.com")])
req("Host en double (bon puis evil.com)", [("Host", H), ("Host", "evil.com")])
req("Host LOCALHOST:<port> (casse)", [("Host", f"LOCALHOST:{P}")])
req("Origin http://127.0.0.1:9.evil.com", [("Host", H), ("Origin", "http://127.0.0.1:9.evil.com")])
req("Origin en double (bon puis evil)", [("Host", H), ("Origin", f"http://127.0.0.1:{P}"), ("Origin", "http://evil.com")])
req("Origin HTTP://127.0.0.1:<port> (casse)", [("Host", H), ("Origin", f"HTTP://127.0.0.1:{P}")])
req("Origin moz-extension://abc", [("Host", H), ("Origin", "moz-extension://abc")])
req("Origin http://evil.com (liste contient http://*)", [("Host", H), ("Origin", "http://evil.com")])

# en-têtes en double passés directement au middleware (uvicorn/h11 refuse déjà un Host en double avec 400)
import asyncio
from starlette.requests import Request
from mcp.server.transport_security import TransportSecurityMiddleware
mw = TransportSecurityMiddleware(ts)
def direct(label, headers):
    scope = {"type": "http", "method": "POST", "path": "/mcp", "headers": [(k.lower().encode(), v.encode()) for k, v in headers] + [(b"content-type", b"application/json")]}
    r = asyncio.run(mw.validate_request(Request(scope), is_post=True))
    print(f"  direct {label:37} -> {'accepté (None)' if r is None else r.status_code}")
direct("Host en double (bon puis evil.com)", [("Host", H), ("Host", "evil.com")])
direct("Origin en double (bon puis evil)", [("Host", H), ("Origin", f"http://127.0.0.1:{P}"), ("Origin", "http://evil.com")])
