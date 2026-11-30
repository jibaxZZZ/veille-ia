# Faux endpoint /v1/responses (SSE minimal) pour Codex CLI : répond "ok" à chaque tour, journalise les requêtes.
import json, sys, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
LOG = sys.argv[2]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        b = json.dumps({"models": [], "data": []}).encode()
        self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("content-length", 0)))
        try:
            d = json.loads(raw); open(LOG, "a").write(json.dumps({"path": self.path, "instructions_len": len(str(d.get("instructions",""))), "input": d.get("input")}) + "\n")
        except Exception as e: open(LOG, "a").write(f"non-json {self.path} {e}\n")
        rid = "resp_" + uuid.uuid4().hex[:8]
        msg = {"type": "message", "role": "assistant", "id": "msg_" + rid, "content": [{"type": "output_text", "text": "ok"}]}
        evs = [{"type": "response.created", "response": {"id": rid}},
               {"type": "response.output_item.done", "item": msg},
               {"type": "response.completed", "response": {"id": rid, "usage": {"input_tokens": 1, "input_tokens_details": None, "output_tokens": 1, "output_tokens_details": None, "total_tokens": 2}}}]
        self.send_response(200); self.send_header("content-type", "text/event-stream"); self.end_headers()
        for e in evs: self.wfile.write(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n".encode())
        self.wfile.flush()
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
