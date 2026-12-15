# usage: python -I scan.py <reason> ; faux serveur qui renvoie une version de plugin dont content_scan.reason = <reason>,
# lue via versions.retrieve() (beta en 2.20.0, beta et hors bêta en 2.21.0), puis comparée aux deux graphies.
import json, sys, threading, anthropic
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
reason = sys.argv[1]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        b = json.dumps({"id": "plugver_1", "plugin_id": "plugin_1", "type": "plugin_version", "created_at": "2026-12-14T00:00:00Z",
                        "content_scan": {"status": "completed", "assessment": "fail", "reason": reason}}).encode()
        self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
c = anthropic.Anthropic(api_key="fausse-cle-test", base_url=f"http://127.0.0.1:{srv.server_port}", max_retries=0)
print("anthropic", anthropic.__version__, "| reason servie =", repr(reason))
roots = [("beta", c.beta.organization.plugins.versions)]
if hasattr(c.organization, "plugins"): roots.append(("GA", c.organization.plugins.versions))
for name, r in roots:
    try:
        v = r.retrieve("plugver_1", plugin_id="plugin_1")
        s = v.content_scan.reason
        print(f"{name}: reason lue = {s!r} | == 'credential-exposure': {s == 'credential-exposure'} | == 'credential_exposure': {s == 'credential_exposure'}")
    except Exception as e: print(name, "EXCEPTION", type(e).__name__, str(e)[:200])
srv.shutdown()
