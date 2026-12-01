# Faux /v1/messages (SSE). Mode "ok" : toujours le texte FIN-DU-MOCK.
# Mode "edit" : appel 1 -> tool_use Read(argv[4]) ; appel 2 -> tool_use Edit(argv[4], "AB" -> "XY") ; ensuite texte.
# Chaque requête est consignée avec les tool_result reçus (300 car.) et la liste des outils offerts au modèle.
# usage: mock_api.py <port> <log> <mode> [chemin]
import json, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, logp, mode = int(sys.argv[1]), sys.argv[2], sys.argv[3]
rpath = sys.argv[4] if len(sys.argv) > 4 else ""
state = {"n": 0}
def ev(t, d): return f"event: {t}\ndata: {json.dumps(d)}\n\n".encode()
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.send_header("content-type","application/json"); self.end_headers(); self.wfile.write(b'{"data":[]}')
    def do_HEAD(self):
        self.send_response(200); self.end_headers()
    def do_POST(self):
        n = int(self.headers.get("content-length", 0)); body = json.loads(self.rfile.read(n) or b"{}")
        if "count_tokens" in self.path:
            self.send_response(200); self.send_header("content-type","application/json"); self.end_headers(); self.wfile.write(b'{"input_tokens":10}'); return
        msgs = body.get("messages", [])
        tr = [b for m in msgs if m.get("role") == "user" and isinstance(m.get("content"), list) for b in m["content"] if isinstance(b, dict) and b.get("type") == "tool_result"]
        tools = sorted(t.get("name","?") for t in body.get("tools", []))
        state["n"] += 1
        open(logp, "a").write(f"POST {self.path} n={state['n']} outils={len(tools)} tool_result={json.dumps(tr[-1:])[:300] if tr else '-'}\n")
        msg = {"id":"msg_mock","type":"message","role":"assistant","model":body.get("model"),"content":[],"stop_reason":None,"stop_sequence":None,"usage":{"input_tokens":10,"output_tokens":1}}
        self.send_response(200); self.send_header("content-type","text/event-stream"); self.end_headers()
        self.wfile.write(ev("message_start",{"type":"message_start","message":msg}))
        step = None
        if mode == "edit":
            if len(tr) == 0: step = ("Read", {"file_path": rpath})
            elif len(tr) == 1: step = ("Edit", {"file_path": rpath, "old_string": "AB", "new_string": "XY"})
        if step:
            blk = {"type":"tool_use","id":f"toolu_mock{len(tr)}","name":step[0],"input":{}}
            self.wfile.write(ev("content_block_start",{"type":"content_block_start","index":0,"content_block":blk}))
            self.wfile.write(ev("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"input_json_delta","partial_json":json.dumps(step[1])}}))
            self.wfile.write(ev("content_block_stop",{"type":"content_block_stop","index":0}))
            self.wfile.write(ev("message_delta",{"type":"message_delta","delta":{"stop_reason":"tool_use","stop_sequence":None},"usage":{"output_tokens":3}}))
        else:
            self.wfile.write(ev("content_block_start",{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}))
            self.wfile.write(ev("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"FIN-DU-MOCK"}}))
            self.wfile.write(ev("content_block_stop",{"type":"content_block_stop","index":0}))
            self.wfile.write(ev("message_delta",{"type":"message_delta","delta":{"stop_reason":"end_turn","stop_sequence":None},"usage":{"output_tokens":3}}))
        self.wfile.write(ev("message_stop",{"type":"message_stop"}))
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
