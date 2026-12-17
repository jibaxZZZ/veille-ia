# Clé API factice avec espaces/retours à la ligne -> que reçoit le serveur, et le traceback contient-il la clé ?
# Faux serveur local qui consigne repr(x-api-key) / repr(authorization). Aucune vraie API.
import json, threading, traceback, anthropic
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
seen = []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        self.rfile.read(int(self.headers.get("content-length", 0)))
        seen.append((self.headers.get("x-api-key"), self.headers.get("authorization")))
        b = json.dumps({"id":"msg_1","type":"message","role":"assistant","model":"m","content":[{"type":"text","text":"ok"}],
                        "stop_reason":"end_turn","stop_sequence":None,"usage":{"input_tokens":1,"output_tokens":1}}).encode()
        self.send_response(200); self.send_header("content-type","application/json"); self.send_header("content-length",str(len(b))); self.end_headers(); self.wfile.write(b)
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{srv.server_port}"
print("anthropic", anthropic.__version__)
cases = [("api_key", "cle-factice-AAA\n"), ("api_key", "\ncle-factice-BBB"), ("api_key", "cle-factice-CCC "), ("api_key", " cle-factice-DDD"),
         ("api_key", "cle-fac\ntice-EEE"), ("auth_token", "jeton-factice-FFF\n"), ("auth_token", "jeton-fac\ntice-GGG")]
for kind, val in cases:
    seen.clear()
    c = anthropic.Anthropic(base_url=url, max_retries=0, **{kind: val})
    try:
        c.messages.create(model="m", max_tokens=1, messages=[{"role":"user","content":"x"}])
        print(f"{kind}={val!r} -> OK, recu: {seen[-1] if seen else 'rien'}")
    except Exception as e:
        tb = traceback.format_exc()
        secret = val.strip().split("\n")[-1]
        print(f"{kind}={val!r} -> {type(e).__name__}: {str(e)[:90]!r} | recu: {seen or 'rien'} | fragment {secret!r} dans traceback: {secret in tb} | clé entière repr dans traceback: {repr(val)[1:-1] in tb}")
