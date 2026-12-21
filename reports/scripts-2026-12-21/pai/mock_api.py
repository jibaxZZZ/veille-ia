# Faux /v1/messages (SSE), hors réseau. usage: mock_api.py <port> <log>
# Si un outil dont le nom finit par "add" est offert et qu'aucun tool_result n'est présent : tool_use add(a=2,b=3).
# Sinon : texte "RESULTAT=<dernier tool_result>". Consigne : noms d'outils offerts, extrait du system, marqueurs cherchés.
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, logp = int(sys.argv[1]), sys.argv[2]
st = {"n": 0}
def ev(t, d): return f"event: {t}\ndata: {json.dumps(d)}\n\n".encode()
def L(s): open(logp, "a").write(s + "\n")
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.send_header("content-type","application/json"); self.end_headers(); self.wfile.write(b'{"data":[]}')
    def do_HEAD(self): self.send_response(200); self.end_headers()
    def do_POST(self):
        n = int(self.headers.get("content-length", 0)); raw = self.rfile.read(n) or b"{}"; body = json.loads(raw)
        if "count_tokens" in self.path:
            self.send_response(200); self.send_header("content-type","application/json"); self.end_headers(); self.wfile.write(b'{"input_tokens":10}'); return
        st["n"] += 1
        msgs = body.get("messages", [])
        trs = [b for m in msgs if isinstance(m.get("content"), list) for b in m["content"] if isinstance(b, dict) and b.get("type") == "tool_result"]
        tools = [t.get("name") for t in body.get("tools", []) or []]
        sy = body.get("system"); sytxt = " | ".join(b.get("text","")[:90] for b in sy) if isinstance(sy, list) else str(sy)[:270]
        L(f"POST n={st['n']} path={self.path} model={body.get('model')} temperature={body.get('temperature','absent')} outils={tools} tool_results={len(trs)}")
        L(f"   system: {sytxt[:400]!r}")
        for t in ("MARQUEUR-CLAUDEMD", "INSTR-PYDANTIC"):
            L(f"   corps contient {t!r}: {t.encode() in raw}")
        add = [t for t in tools if t.endswith("add")]
        if add and not trs:
            c = {"type":"tool_use","id":f"toolu_m{st['n']}","name":add[0],"input":{"a":2,"b":3}}
        else:
            last = ""
            if trs:
                cc = trs[-1].get("content"); last = cc if isinstance(cc, str) else json.dumps(cc, ensure_ascii=False)
            c = {"type":"text","text":f"RESULTAT={last[:80]}"}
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
