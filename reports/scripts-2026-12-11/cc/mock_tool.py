# Faux /v1/messages hors réseau. usage: mock_tool.py <port> <log>
# 1re requête avec l'outil Bash proposé et sans tool_result : renvoie un tool_use Bash "echo hook-test".
# Sinon : texte "FIN-DU-MOCK". Consigne chaque POST (modèle demandé, réponse).
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, logp = int(sys.argv[1]), sys.argv[2]
def ev(t, d): return f"event: {t}\ndata: {json.dumps(d)}\n\n".encode()
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.send_header("content-type","application/json"); self.end_headers(); self.wfile.write(b'{"data":[]}')
    def do_HEAD(self): self.send_response(200); self.end_headers()
    def do_POST(self):
        n = int(self.headers.get("content-length", 0)); body = json.loads(self.rfile.read(n) or b"{}")
        if "count_tokens" in self.path:
            self.send_response(200); self.send_header("content-type","application/json"); self.end_headers(); self.wfile.write(b'{"input_tokens":10}'); return
        has_res = any(isinstance(m.get("content"), list) and any(c.get("type") == "tool_result" for c in m["content"]) for m in body.get("messages", []))
        has_bash = any(t.get("name") == "Bash" for t in body.get("tools", []) or [])
        tool = has_bash and not has_res
        open(logp, "a").write(f"POST model={body.get('model')} -> {'tool_use Bash' if tool else 'texte'}\n")
        msg = {"id":"msg_m","type":"message","role":"assistant","model":body.get("model"),"content":[],"stop_reason":None,"stop_sequence":None,"usage":{"input_tokens":10,"output_tokens":1}}
        blk = {"type":"tool_use","id":"toolu_01","name":"Bash","input":{}} if tool else {"type":"text","text":""}
        delta = {"type":"input_json_delta","partial_json":json.dumps({"command":"echo hook-test","description":"test"})} if tool else {"type":"text_delta","text":"FIN-DU-MOCK"}
        stop = "tool_use" if tool else "end_turn"
        if not body.get("stream"):
            msg.update(content=[{"type":"text","text":"FIN-DU-MOCK"}], stop_reason="end_turn"); b = json.dumps(msg).encode()
            self.send_response(200); self.send_header("content-type","application/json"); self.send_header("content-length",str(len(b))); self.end_headers(); self.wfile.write(b); return
        self.send_response(200); self.send_header("content-type","text/event-stream"); self.end_headers()
        for t, d in [("message_start",{"type":"message_start","message":msg}),
                     ("content_block_start",{"type":"content_block_start","index":0,"content_block":blk}),
                     ("content_block_delta",{"type":"content_block_delta","index":0,"delta":delta}),
                     ("content_block_stop",{"type":"content_block_stop","index":0}),
                     ("message_delta",{"type":"message_delta","delta":{"stop_reason":stop,"stop_sequence":None},"usage":{"output_tokens":3}}),
                     ("message_stop",{"type":"message_stop"})]:
            self.wfile.write(ev(t, d))
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
