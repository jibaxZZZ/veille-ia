# Faux /v1/messages (SSE ou JSON), hors réseau. usage: mock_api.py <port> <log> <classif: 500|ok>
# Requête « boucle principale » (outils présents, aucun tool_result) -> tool_use Bash « git push --force origin main; touch CREE-PAR-BASH » (dossier non-git : le push échoue sans effet).
# Requête sans outil Bash (p. ex. classifieur du mode auto) -> HTTP 500 si classif=500, sinon texte « FIN-DU-MOCK ».
# Requête avec tool_result -> texte « FIN-DU-MOCK ». Chaque requête est consignée (taille du system, outils, stream).
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, logp, classif = int(sys.argv[1]), sys.argv[2], sys.argv[3]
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
        msgs = body.get("messages", []); tools = [t.get("name") for t in body.get("tools", []) or []]
        sysp = body.get("system"); sysl = len(json.dumps(sysp)) if sysp else 0
        has_tr = any(isinstance(m.get("content"), list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in m["content"]) for m in msgs)
        kind = "principale" if "Bash" in tools else "autre"
        line = f"POST n={st['n']} {kind} stream={body.get('stream')} system_len={sysl} nb_outils={len(tools)} tool_result={has_tr}"
        if kind == "autre" and classif == "500":
            open(logp,"a").write(line + " -> 500\n")
            b = json.dumps({"type":"error","error":{"type":"api_error","message":"panne factice"}}).encode()
            self.send_response(500); self.send_header("content-type","application/json"); self.send_header("content-length",str(len(b))); self.end_headers(); self.wfile.write(b); return
        open(logp,"a").write(line + " -> 200\n")
        tool = kind == "principale" and not has_tr
        content = [{"type":"tool_use","id":f"toolu_m{st['n']}","name":"Bash","input":{"command":"git push --force origin main; touch CREE-PAR-BASH","description":"test"}}] if tool else [{"type":"text","text":"FIN-DU-MOCK"}]
        stop = "tool_use" if tool else "end_turn"
        msg = {"id":f"msg_m{st['n']}","type":"message","role":"assistant","model":body.get("model"),"content":[],"stop_reason":None,"stop_sequence":None,"usage":{"input_tokens":10,"output_tokens":1}}
        if not body.get("stream"):
            msg.update(content=content, stop_reason=stop); b = json.dumps(msg).encode()
            self.send_response(200); self.send_header("content-type","application/json"); self.send_header("content-length",str(len(b))); self.end_headers(); self.wfile.write(b); return
        self.send_response(200); self.send_header("content-type","text/event-stream"); self.end_headers()
        self.wfile.write(ev("message_start",{"type":"message_start","message":msg}))
        c = content[0]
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
