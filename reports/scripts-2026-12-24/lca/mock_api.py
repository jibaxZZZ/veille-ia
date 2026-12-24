# faux /v1/messages : réponses fixées selon le mode (argv[2]); consigne la requête dans argv[3]
import json, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
PORT, MODE, LOG = int(sys.argv[1]), sys.argv[2], sys.argv[3]
def content():
    if MODE in ("multi", "multi_stream"):
        return [{"type": "text", "text": "Je cherche. Brouillon : {\"ville\": \"Lyon\", \"pop\": 1}"},
                {"type": "server_tool_use", "id": "srvtoolu_1", "name": "web_search", "input": {"query": "pop paris"}},
                {"type": "web_search_tool_result", "tool_use_id": "srvtoolu_1", "content": []},
                {"type": "text", "text": "{\"ville\": \"Paris\", \"pop\": 2100000}"}]
    return [{"type": "text", "text": "{\"ville\": \"Paris\", \"pop\": 2100000}"}]
STOP = "schema_enforcement_failed" if MODE.startswith("sef") else "end_turn"
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        with open(LOG, "a") as f:
            f.write(json.dumps({"output_config": body.get("output_config"), "tools": [t.get("name") for t in body.get("tools", [])], "stream": body.get("stream", False)}) + "\n")
        msg = {"id": "msg_1", "type": "message", "role": "assistant", "model": body["model"], "content": content(),
               "stop_reason": STOP, "stop_sequence": None, "usage": {"input_tokens": 3, "output_tokens": 7}}
        if not body.get("stream"):
            out = json.dumps(msg).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(out))); self.end_headers(); self.wfile.write(out); return
        self.send_response(200); self.send_header("content-type", "text/event-stream"); self.end_headers()
        def ev(t, d): self.wfile.write(f"event: {t}\ndata: {json.dumps(d)}\n\n".encode()); self.wfile.flush()
        start = dict(msg, content=[], stop_reason=None, usage={"input_tokens": 3, "output_tokens": 0})
        ev("message_start", {"type": "message_start", "message": start})
        for i, b in enumerate(msg["content"]):
            if b["type"] == "text":
                ev("content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "text", "text": ""}})
                t = b["text"]; h = len(t) // 2
                for part in (t[:h], t[h:]):
                    ev("content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "text_delta", "text": part}})
            else:
                ev("content_block_start", {"type": "content_block_start", "index": i, "content_block": b})
            ev("content_block_stop", {"type": "content_block_stop", "index": i})
        ev("message_delta", {"type": "message_delta", "delta": {"stop_reason": STOP, "stop_sequence": None}, "usage": {"output_tokens": 7}})
        ev("message_stop", {"type": "message_stop"})
HTTPServer(("127.0.0.1", PORT), H).serve_forever()
