# usage: python -I plugins.py ; faux serveur HTTP local (thread) qui consigne méthode, chemin et en-tête anthropic-beta.
import json, threading, anthropic
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
seen = []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _r(self):
        n = int(self.headers.get("content-length", 0) or 0); self.rfile.read(n)
        seen.append((self.command, self.path, self.headers.get("anthropic-beta")))
        b = json.dumps({"data": [], "has_more": False, "first_id": None, "last_id": None, "next_page": None}).encode()
        self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    do_GET = do_POST = _r
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
c = anthropic.Anthropic(api_key="fausse-cle-test", base_url=f"http://127.0.0.1:{srv.server_port}", max_retries=0)
print("anthropic", anthropic.__version__)
print("client.organization.plugins existe:", hasattr(c.organization, "plugins"))
print("client.beta.organization.plugins existe:", hasattr(c.beta.organization, "plugins"))
ist = c.beta.organization.plugins.installation_settings
print("beta installation_settings: set =", hasattr(ist, "set"), "| update =", hasattr(ist, "update"))
def call(label, f):
    try: f(); print(label, "OK ->", seen[-1])
    except Exception as e: print(label, "EXCEPTION", type(e).__name__, str(e)[:150])
call("beta.organization.plugins.list()", lambda: list(c.beta.organization.plugins.list()))
if hasattr(c.organization, "plugins"):
    call("organization.plugins.list()", lambda: list(c.organization.plugins.list()))
# content_scan.reason : ancienne valeur kebab-case et nouvelle snake_case
try:
    from anthropic.types.organization.plugin_content_scan import PluginContentScan as M
except ImportError:
    from anthropic.types.beta.organization.beta_plugin_content_scan import BetaPluginContentScan as M
for r in ("credential-exposure", "credential_exposure"):
    try:
        s = M.model_validate({"status": "completed", "assessment": "fail", "reason": r})
        print(f"{M.__name__} reason={r!r} -> {s.reason!r} | == 'credential-exposure': {s.reason == 'credential-exposure'}")
    except Exception as e: print(f"{M.__name__} reason={r!r} -> EXCEPTION {type(e).__name__}")
srv.shutdown()
