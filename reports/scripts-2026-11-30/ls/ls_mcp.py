# LangSmith 0.16.3 : traçage MCP client + serveur (in-process, mcp 2.x), runs capturés par un faux endpoint LangSmith local.
import asyncio, json, sys, threading, time, logging, gzip
from http.server import BaseHTTPRequestHandler, HTTPServer
import langsmith
print("langsmith", langsmith.__version__, "| scénario:", sys.argv[1])
try:
    from langsmith.integrations.mcp import wrap_mcp_client, wrap_mcp_server
except ImportError as e:
    print("  import langsmith.integrations.mcp : ImportError", e); sys.exit(3)
from langsmith import Client as LSClient, tracing_context, traceable
from mcp import Client
from mcp.server.mcpserver import MCPServer
logging.disable(logging.CRITICAL)
RUNS = {}
class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _rec(self):
        raw = self.rfile.read(int(self.headers.get("content-length", 0)))
        if self.headers.get("content-encoding") == "gzip": raw = gzip.decompress(raw)
        try:
            d = json.loads(raw)
            for r in (d if isinstance(d, list) else d.get("post", []) + d.get("patch", []) if "post" in d else [d]):
                rid = r.get("id") or self.path.rsplit("/", 1)[-1]
                RUNS.setdefault(rid, {}).update({k: v for k, v in r.items() if v is not None})
        except Exception: pass
        self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(b"{}")
    do_POST = do_PATCH = _rec
    def do_GET(self):
        self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(b"{}")
srv = HTTPServer(("127.0.0.1", 0), Fake); threading.Thread(target=srv.serve_forever, daemon=True).start()
ls = LSClient(api_url=f"http://127.0.0.1:{srv.server_address[1]}", api_key="cle-factice-de-test", auto_batch_tracing=False)
sc = sys.argv[1]
server = MCPServer("meteo")
@server.tool()
def meteo(ville: str) -> str:
    if ville == "erreur": raise ValueError("ville inconnue")
    return f"beau a {ville}"
wrap_mcp_server(server, distributed_tracing=(sc != "srv_off"))
@traceable(name="agent", run_type="chain")
async def agent(c, ville, meta=None):
    return (await c.call_tool("meteo", {"ville": ville}, meta=meta)).content[0].text
async def main():
    async with Client(server) as c:
        c = wrap_mcp_client(c, distributed_tracing=True)
        with tracing_context(enabled=True, client=ls, project_name="veille-test"):
            if sc == "malforme":
                print("  résultat :", (await c.call_tool.__wrapped__("meteo", {"ville": "Lyon"}, meta={"langsmith-trace": "pas-un-dotted-order", "baggage": "x"})).content[0].text)
            else:
                print("  résultat :", await agent(c, "erreur" if sc == "erreur" else "Paris"))
asyncio.run(main()); ls.flush(); time.sleep(0.5)
runs = sorted(RUNS.values(), key=lambda r: r.get("dotted_order", ""))
ids = {r.get("id"): r.get("name") for r in runs}
for r in runs:
    print(f"  run {r.get('name')!s:6} type={r.get('run_type')} trace={'T'+str(sorted({x.get('trace_id') for x in runs}).index(r.get('trace_id')))} parent={ids.get(r.get('parent_run_id'), r.get('parent_run_id'))} "
          f"projet={r.get('session_name')} meta.ls_integration={(r.get('extra') or {}).get('metadata', {}).get('ls_integration')} error={str(r.get('error'))[:40]}")
print("  traces distinctes :", len({r.get('trace_id') for r in runs}), "| runs :", len(runs))
