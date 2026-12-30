"""Faux serveur Anthropic /v1/messages (localhost) qui imite deux validations de l'API : texte système blanc et tool_use.input non objet -> 400. Enregistre chaque requête."""
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
OUT = sys.argv[2]
OK = {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "stop_reason": "end_turn",
      "usage": {"input_tokens": 10, "output_tokens": 5}, "content": [{"type": "text", "text": "fin"}]}
def check(b):
    s = b.get("system")
    blocks = [{"type": "text", "text": s}] if isinstance(s, str) else (s or [])
    for x in blocks:
        if isinstance(x.get("text"), str) and not x["text"].strip():
            return "system: text content blocks must contain non-whitespace text"
    for i, m in enumerate(b["messages"]):
        for j, c in enumerate(m["content"] if isinstance(m["content"], list) else []):
            if c.get("type") == "tool_use" and not isinstance(c.get("input"), dict):
                return f"messages.{i}.content.{j}.tool_use.input: Input should be an object"
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        open(OUT, "a").write(json.dumps(body) + "\n")
        err = check(body)
        r, code = ({"type": "error", "error": {"type": "invalid_request_error", "message": err}}, 400) if err else (OK, 200)
        b = json.dumps(r).encode(); self.send_response(code)
        self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
