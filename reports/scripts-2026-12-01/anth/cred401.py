# Faux serveur /v1/messages : refuse (401) le jeton "jeton-factice-1", accepte les autres.
# Fournisseur de jetons factice qui compte ses appels. usage: cred401.py <scenario>
#  r0   : max_retries=0, deux appels successifs
#  r2   : max_retries=2 (défaut proche), un appel
#  hook : max_retries=2, un hook httpx2 de requête réécrit Authorization en "Bearer <jeton>-via-hook"
import sys, json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import anthropic, httpx2
from anthropic.lib.credentials import AccessToken
seen = []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        self.rfile.read(int(self.headers.get("content-length", 0)))
        auth = self.headers.get("authorization", ""); seen.append(auth.replace("Bearer ", ""))
        if "jeton-factice-1" in auth:
            b = json.dumps({"type": "error", "error": {"type": "authentication_error", "message": "jeton refusé"}}).encode(); code = 401
        else:
            b = json.dumps({"id": "msg_x", "type": "message", "role": "assistant", "model": "m", "content": [{"type": "text", "text": "ok"}],
                            "stop_reason": "end_turn", "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}).encode(); code = 200
        self.send_response(code); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
n = {"c": 0}
def provider(*, force_refresh=False):
    n["c"] += 1
    return AccessToken(f"jeton-factice-{n['c']}", expires_at=int(time.time()) + 3600)
sc = sys.argv[1]
kw = {}
if sc == "hook":
    def h(req):
        a = req.headers.get("authorization", "")
        if a: req.headers["authorization"] = a + "-via-hook"
    kw["http_client"] = httpx2.Client(event_hooks={"request": [h]})
c = anthropic.Anthropic(credentials=provider, base_url=f"http://127.0.0.1:{srv.server_port}", max_retries=0 if sc == "r0" else 2, **kw)
print("anthropic", anthropic.__version__, "| scénario", sc)
for i in range(2 if sc == "r0" else 1):
    try:
        r = c.messages.create(model="claude-test", max_tokens=5, messages=[{"role": "user", "content": "x"}])
        print(f"appel {i+1} : OK texte={r.content[0].text}")
    except anthropic.APIStatusError as e:
        print(f"appel {i+1} : {type(e).__name__} HTTP {e.status_code}")
print("jetons reçus par le serveur :", seen)
print("appels au fournisseur :", n["c"])
