# Faux /v1/messages (SSE ou JSON), hors réseau. usage: mock_api.py <port> <log>
# Consigne pour chaque requête principale (qui offre des outils) : modèle demandé, outils, nb de tool_result, dernier tool_result.
# MOCKMODE=text : réponse texte "FIN-DU-MOCK".
# MOCKMODE=refusal : réponse texte "REFUS-FILTRE" avec stop_reason "refusal" (filtre de contenu).
# MOCKMODE=so : 1er appel -> tool_use StructuredOutput {"ok": true} ; ensuite texte.
# MOCKMODE=bash : 1er appel -> tool_use Bash avec MOCKCMD ; ensuite texte.
import json, sys, os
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
        msgs = body.get("messages", [])
        trs = [b for m in msgs if isinstance(m.get("content"), list) for b in m["content"] if isinstance(b, dict) and b.get("type") == "tool_result"]
        tools = [t.get("name") for t in body.get("tools", []) or []]
        mode = os.environ.get("MOCKMODE", "text"); stop = "end_turn"
        if not tools:
            L(f"annexe model={body.get('model')}")
            c = {"type":"text","text":"annexe"}
        else:
            st["n"] += 1
            last = ""
            if trs:
                cc = trs[-1].get("content"); last = cc if isinstance(cc, str) else json.dumps(cc, ensure_ascii=False)
            L(f"POST n={st['n']} model={body.get('model')} effort={json.dumps(body.get('output_config') or body.get('thinking'))} nb_outils={len(tools)} StructuredOutput={'StructuredOutput' in tools} tool_results={len(trs)} dernier_tool_result={last[:400]!r}")
            if mode == "refusal" and not trs:
                c = {"type":"text","text":"REFUS-FILTRE"}; stop = "refusal"
            elif mode == "so" and not trs:
                c = {"type":"tool_use","id":f"toolu_m{st['n']}","name":"StructuredOutput","input":{"ok": True}}
            elif mode == "bash" and not trs:
                c = {"type":"tool_use","id":f"toolu_m{st['n']}","name":"Bash","input":{"command":os.environ["MOCKCMD"],"description":"test"}}
            else:
                c = {"type":"text","text":"FIN-DU-MOCK"}
        if c["type"] == "tool_use": stop = "tool_use"
        msg = {"id":f"msg_m{st['n']}","type":"message","role":"assistant","model":body.get("model"),"content":[],"stop_reason":None,"stop_sequence":None,"usage":{"input_tokens":int(os.environ.get("MOCKIN") or 10),"output_tokens":1}}
        if not body.get("stream"):
            msg.update(content=[c], stop_reason=stop); b = json.dumps(msg).encode()
            self.send_response(200); self.send_header("content-type","application/json"); self.send_header("content-length",str(len(b))); self.end_headers(); self.wfile.write(b); return
        self.send_response(200); self.send_header("content-type","text/event-stream"); self.end_headers()
        self.wfile.write(ev("message_start",{"type":"message_start","message":msg}))
        if c["type"] == "tool_use":
            self.wfile.write(ev("content_block_start",{"type":"content_block_start","index":0,"content_block":{**c,"input":{}}}))
            self.wfile.write(ev("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"input_json_delta","partial_json":json.dumps(c["input"])}}))
        else:
            self.wfile.write(ev("content_block_start",{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}))
            self.wfile.write(ev("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":c["text"]}}))
        self.wfile.write(ev("content_block_stop",{"type":"content_block_stop","index":0}))
        self.wfile.write(ev("message_delta",{"type":"message_delta","delta":{"stop_reason":stop,"stop_sequence":None},"usage":{"output_tokens":int(os.environ.get("MOCKOUT") or 3)}}))
        self.wfile.write(ev("message_stop",{"type":"message_stop"}))
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
