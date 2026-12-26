"""Faux serveur Anthropic /v1/messages (localhost) : réponse fixe thinking/texte/thinking/texte/tool_use, enregistre chaque requête dans reqs.jsonl."""
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
OUT = sys.argv[2]
RESP = {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "stop_reason": "tool_use",
        "usage": {"input_tokens": 10, "output_tokens": 20},
        "content": [{"type": "thinking", "thinking": "je réfléchis A", "signature": "SIG-A"},
                    {"type": "text", "text": "Texte-1. "},
                    {"type": "thinking", "thinking": "je réfléchis B", "signature": "SIG-B"},
                    {"type": "text", "text": "Texte-2."},
                    {"type": "tool_use", "id": "toolu_1", "name": "meteo", "input": {"ville": "Paris"}}]}
FINAL = {"id": "msg_2", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "stop_reason": "end_turn",
         "usage": {"input_tokens": 10, "output_tokens": 5}, "content": [{"type": "text", "text": "fin"}]}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        open(OUT, "a").write(json.dumps(body) + "\n")
        r = FINAL if any(m["role"] == "assistant" for m in body["messages"]) else RESP
        b = json.dumps(r).encode(); self.send_response(200)
        self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
