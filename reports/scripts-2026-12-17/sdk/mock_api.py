# MOCKUSER=1 : consigne le dernier bloc texte utilisateur contenant MARQ. Sans MOCKCMD : réponse texte directe.
# Faux /v1/messages (SSE), hors réseau. usage: mock_api.py <port> <log>
# 1er appel (0 tool_result) -> tool_use Bash avec la commande de MOCKCMD ; ensuite texte FIN-DU-MOCK.
# MOCKTOOLFILE=<json {"name","input"}> : 1er appel -> ce tool_use (prioritaire sur MOCKCMD).
# MOCKGREP=a,b : consigne si chaque terme figure dans le corps brut de la requête.
# Chaque requête est consignée : n, nb de tool_result, et le contenu du dernier tool_result (120 car.).
import json, sys, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, logp = int(sys.argv[1]), sys.argv[2]
st = {"n": 0}
def ev(t, d): return f"event: {t}\ndata: {json.dumps(d)}\n\n".encode()
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.send_header("content-type","application/json"); self.end_headers(); self.wfile.write(b'{"data":[]}')
    def do_HEAD(self): self.send_response(200); self.end_headers()
    def do_POST(self):
        n = int(self.headers.get("content-length", 0)); raw = self.rfile.read(n) or b"{}"; body = json.loads(raw)
        if "count_tokens" in self.path:
            self.send_response(200); self.send_header("content-type","application/json"); self.end_headers(); self.wfile.write(b'{"input_tokens":10}'); return
        msgs = body.get("messages", [])
        trs = [b for m in msgs if isinstance(m.get("content"), list) for b in m["content"] if isinstance(b, dict) and b.get("type") == "tool_result"]
        tools = [t.get("name") for t in body.get("tools", []) or []]
        if "Bash" not in tools:  # requêtes annexes (titre, etc.)
            c = {"type":"text","text":"annexe"}
        else:
            st["n"] += 1
            last = ""
            if trs:
                cc = trs[-1].get("content"); last = cc if isinstance(cc, str) else json.dumps(cc, ensure_ascii=False)
            open(logp,"a").write(f"POST n={st['n']} tool_results={len(trs)} dernier_tool_result={last[:400]!r}\n")
            if os.environ.get("MOCKUSER"):
                ut=[b.get("text","") for m in msgs if m.get("role")=="user" for b in (m["content"] if isinstance(m.get("content"),list) else [{"text":m.get("content","")}]) if isinstance(b,dict) and "MARQ" in b.get("text","")]
                open(logp,"a").write(f"   texte utilisateur MARQ: {ut[-1][:300]!r}\n" if ut else "   texte utilisateur MARQ: absent\n")
            for t in filter(None, os.environ.get("MOCKGREP","").split(",")):
                open(logp,"a").write(f"   corps contient {t!r}: {t.encode() in raw}\n")
            if not trs and os.environ.get("MOCKTOOLFILE"):
                c = {"type":"tool_use","id":f"toolu_m{st['n']}", **json.load(open(os.environ["MOCKTOOLFILE"]))}
            elif not trs and os.environ.get("MOCKCMD"):
                c = {"type":"tool_use","id":f"toolu_m{st['n']}","name":"Bash","input":{"command":os.environ["MOCKCMD"],"description":"test"}}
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
