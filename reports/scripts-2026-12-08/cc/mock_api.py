# Faux /v1/messages (SSE), hors réseau. usage: mock_api.py <port> <log> <mode>
# Mode "ok"   : toujours le texte FIN-DU-MOCK.
# Mode "edit" : selon le nombre de tool_result déjà présents : 0 -> tool_use Read mix.txt ; 1 -> tool_use Edit mix.txt
#               (old_string "beta", new_string "BETA") ; 2+ -> texte FIN-DU-MOCK.
# Chaque requête est consignée : n, max_tokens demandé, nb de tool_result.
import json, sys, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, logp, mode = int(sys.argv[1]), sys.argv[2], sys.argv[3]
st = {"n": 0}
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
        st["n"] += 1
        msgs = body.get("messages", [])
        ntr = sum(1 for m in msgs if isinstance(m.get("content"), list) for b in m["content"] if isinstance(b, dict) and b.get("type") == "tool_result")
        tools = [t.get("name") for t in body.get("tools", []) or []]
        open(logp,"a").write(f"POST n={st['n']} max_tokens={body.get('max_tokens')} nb_outils={len(tools)} tool_results={ntr}\n")
        cwd = os.environ.get("PROJ", "")
        if mode == "edit" and "Edit" in tools and ntr == 0:
            c = {"type":"tool_use","id":f"toolu_m{st['n']}","name":"Read","input":{"file_path":f"{cwd}/mix.txt"}}
        elif mode == "edit" and "Edit" in tools and ntr == 1:
            c = {"type":"tool_use","id":f"toolu_m{st['n']}","name":"Edit","input":{"file_path":f"{cwd}/mix.txt","old_string":"beta","new_string":"BETA"}}
        else:
            c = {"type":"text","text":"FIN-DU-MOCK"}
        tool = c["type"] == "tool_use"; stop = "tool_use" if tool else "end_turn"
        msg = {"id":f"msg_m{st['n']}","type":"message","role":"assistant","model":body.get("model"),"content":[],"stop_reason":None,"stop_sequence":None,"usage":{"input_tokens":10,"output_tokens":1}}
        if not body.get("stream"):
            msg.update(content=[c], stop_reason=stop); b = json.dumps(msg).encode()
            self.send_response(200); self.send_header("content-type","application/json"); self.send_header("content-length",str(len(b))); self.end_headers(); self.wfile.write(b); return
        self.send_response(200); self.send_header("content-type","text/event-stream"); self.end_headers()
        self.wfile.write(ev("message_start",{"type":"message_start","message":msg}))
        if tool:
            self.wfile.write(ev("content_block_start",{"type":"content_block_start","index":0,"content_block":{**c,"input":{}}}))
            self.wfile.write(ev("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"input_json_delta","partial_json":json.dumps(c["input"])}}))
        else:
            self.wfile.write(ev("content_block_start",{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}))
            self.wfile.write(ev("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":c["text"]}}))
        self.wfile.write(ev("content_block_stop",{"type":"content_block_stop","index":0}))
        self.wfile.write(ev("message_delta",{"type":"message_delta","delta":{"stop_reason":stop,"stop_sequence":None},"usage":{"output_tokens":3}}))
        self.wfile.write(ev("message_stop",{"type":"message_stop"}))
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
