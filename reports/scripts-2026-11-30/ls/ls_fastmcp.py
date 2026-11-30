# wrap_mcp_server sur un serveur FastMCP 4.2.6 (pas un MCPServer du SDK officiel) : refus, ou trace ?
import langsmith, fastmcp
from fastmcp import FastMCP
from langsmith.integrations.mcp import wrap_mcp_server
print("langsmith", langsmith.__version__, "| fastmcp", fastmcp.__version__)
s = FastMCP("f")
print("  type(middleware) :", type(getattr(s, "middleware", None)).__name__)
try:
    (wrap_mcp_server(s) if __import__("sys").argv[1:] != ["temoin"] else None); print("  wrap_mcp_server(FastMCP) : accepté, middleware =", [type(m).__name__ for m in s.middleware])
except TypeError as e:
    print("  wrap_mcp_server(FastMCP) : TypeError", e)
# Appel réel via le client FastMCP en mémoire, runs capturés comme dans ls_mcp.py
import asyncio, json, threading, logging
from http.server import BaseHTTPRequestHandler, HTTPServer
from langsmith import Client as LSClient, tracing_context
logging.disable(logging.CRITICAL)
RUNS = []
class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("content-length", 0)))
        try: RUNS.append(json.loads(raw))
        except Exception: pass
        self.send_response(200); self.end_headers(); self.wfile.write(b"{}")
    do_PATCH = do_POST
srv = HTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=srv.serve_forever, daemon=True).start()
ls = LSClient(api_url=f"http://127.0.0.1:{srv.server_address[1]}", api_key="cle-factice-de-test", auto_batch_tracing=False)
@s.tool
def meteo(ville: str) -> str: return f"beau a {ville}"
async def main():
    async with fastmcp.Client(s) as c:
        with tracing_context(enabled=True, client=ls, project_name="veille-test"):
            try: print("  appel meteo ->", (await c.call_tool("meteo", {"ville": "Paris"})).data)
            except Exception as e: print("  appel meteo -> EXCEPTION", type(e).__name__, str(e)[:150])
asyncio.run(main()); ls.flush()
print("  runs envoyés au faux LangSmith :", len([r for r in RUNS if r.get("name")]), [r.get("name") for r in RUNS if r.get("name")])
