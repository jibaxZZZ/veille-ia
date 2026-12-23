# Faux /v1/messages : réponses coupées à max_tokens avec jeton de reprise. MOCK=two|loop|fail|nores
import json, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
MODE = os.environ.get("MOCK", "two"); LOG = sys.argv[2]
PARTS = ["Bonjour ", "le ", "monde"]
def msg(i, text, stop, token):
    sd = None
    if stop == "max_tokens":
        sd = {"type": "max_tokens", "resumption": ({"type": "available", "token": token} if token else {"type": "unavailable"})}
    return {"id": f"msg_{i}", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
            "content": [{"type": "text", "text": text}], "stop_reason": stop, "stop_sequence": None,
            "stop_details": sd, "usage": {"input_tokens": 10, "output_tokens": 5}}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        res = body.get("resumption"); tok = (res or {}).get("token")
        i = int(tok[1:]) if tok else 0
        last = body["messages"][-1]
        with open(LOG, "a") as f:
            f.write(f"POST {self.path} beta={self.headers.get('anthropic-beta')} resumption={json.dumps(res)} "
                    f"dernier_role={last['role']} dernier_contenu={json.dumps(last['content'], ensure_ascii=False)} stream={body.get('stream', False)}\n")
        if MODE == "fail" and i >= 1:
            self.send_response(500); self.send_header("content-type", "application/json"); self.end_headers()
            self.wfile.write(b'{"type":"error","error":{"type":"api_error","message":"boom"}}'); return
        if MODE == "loop":
            m = msg(i, PARTS[i % 3], "max_tokens", f"T{i+1}")
        elif MODE == "nores":
            m = msg(i, PARTS[0], "max_tokens", None)
        else:
            last_part = i >= len(PARTS) - 1
            m = msg(i, PARTS[i], "end_turn" if last_part else "max_tokens", None if last_part else f"T{i+1}")
        if body.get("stream"):
            self.send_response(200); self.send_header("content-type", "text/event-stream"); self.end_headers()
            start = dict(m, content=[], stop_reason=None, stop_details=None)
            ev = [("message_start", {"type": "message_start", "message": start}),
                  ("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}),
                  ("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": m["content"][0]["text"]}}),
                  ("content_block_stop", {"type": "content_block_stop", "index": 0}),
                  ("message_delta", {"type": "message_delta", "delta": {"stop_reason": m["stop_reason"], "stop_sequence": None, "stop_details": m["stop_details"]}, "usage": {"output_tokens": 5}}),
                  ("message_stop", {"type": "message_stop"})]
            for n, d in ev:
                self.wfile.write(f"event: {n}\ndata: {json.dumps(d)}\n\n".encode())
            return
        out = json.dumps(m).encode()
        self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("request-id", f"req_{i}")
        self.end_headers(); self.wfile.write(out)
HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
