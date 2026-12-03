# Faux /v1/messages (SSE), hors réseau. usage: mock_api.py <port> <log> <mode>
# Mode "ok"       : toujours le texte FIN-DU-MOCK.
# Mode "badinput" : 1er appel -> tool_use Read dont l'entrée JSON est un tableau [1,2] (pas un objet).
#                   Comme l'API réelle, toute requête dont l'historique contient un tool_use à entrée non-objet
#                   reçoit HTTP 400 invalid_request_error. Sinon texte.
# Mode "think"    : réponse avec un bloc thinking signé puis le texte FIN-DU-MOCK.
# Mode "rej400"   : passerelle qui réécrit les erreurs : HTTP 400 corps non-Anthropic {"error":"upstream rejected request"}
#                   si l'historique contient un bloc thinking ; sinon texte.
# Mode "bash"     : 1er appel -> tool_use Bash « echo DEBUT-CMD; sleep 40; echo FIN-CMD » ; ensuite texte FIN-DU-MOCK.
# Chaque requête est consignée : n, nb de messages, présence de thinking, entrées tool_use renvoyées.
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, logp, mode = int(sys.argv[1]), sys.argv[2], sys.argv[3]
state = {"n": 0}
def ev(t, d): return f"event: {t}\ndata: {json.dumps(d)}\n\n".encode()
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.send_header("content-type","application/json"); self.end_headers(); self.wfile.write(b'{"data":[]}')
    def do_HEAD(self):
        self.send_response(200); self.end_headers()
    def err(self, code, body):
        b = json.dumps(body).encode(); self.send_response(code); self.send_header("content-type","application/json")
        self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        n = int(self.headers.get("content-length", 0)); body = json.loads(self.rfile.read(n) or b"{}")
        if "count_tokens" in self.path:
            self.send_response(200); self.send_header("content-type","application/json"); self.end_headers(); self.wfile.write(b'{"input_tokens":10}'); return
        msgs = body.get("messages", [])
        blocks = [(m.get("role"), b) for m in msgs if isinstance(m.get("content"), list) for b in m["content"] if isinstance(b, dict)]
        tu = [b.get("input") for r, b in blocks if r == "assistant" and b.get("type") == "tool_use"]
        th = sum(1 for r, b in blocks if r == "assistant" and b.get("type") in ("thinking", "redacted_thinking"))
        tr = [b for r, b in blocks if r == "user" and b.get("type") == "tool_result"]
        state["n"] += 1
        line = f"POST n={state['n']} messages={len(msgs)} thinking_hist={th} tool_use_inputs={json.dumps(tu)[:120]} tool_result={json.dumps(tr[-1:])[:160] if tr else '-'}"
        if mode == "badinput" and any(not isinstance(i, dict) for i in tu):
            open(logp, "a").write(line + " -> 400 invalid_request_error\n")
            return self.err(400, {"type":"error","error":{"type":"invalid_request_error","message":"messages.1.content.0.tool_use.input: Input should be a valid dictionary"}})
        if mode == "rej400" and th:
            open(logp, "a").write(line + " -> 400 passerelle\n")
            return self.err(400, {"error":"upstream rejected request"})
        open(logp, "a").write(line + " -> 200\n")
        msg = {"id":f"msg_mock{state['n']}","type":"message","role":"assistant","model":body.get("model"),"content":[],"stop_reason":None,"stop_sequence":None,"usage":{"input_tokens":10,"output_tokens":1}}
        self.send_response(200); self.send_header("content-type","text/event-stream"); self.end_headers()
        self.wfile.write(ev("message_start",{"type":"message_start","message":msg}))
        i = 0
        if mode == "badinput" and not tu:
            self.wfile.write(ev("content_block_start",{"type":"content_block_start","index":0,"content_block":{"type":"tool_use","id":"toolu_mock1","name":"Read","input":{}}}))
            self.wfile.write(ev("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"input_json_delta","partial_json":"[1,2]"}}))
            self.wfile.write(ev("content_block_stop",{"type":"content_block_stop","index":0}))
            self.wfile.write(ev("message_delta",{"type":"message_delta","delta":{"stop_reason":"tool_use","stop_sequence":None},"usage":{"output_tokens":3}}))
            self.wfile.write(ev("message_stop",{"type":"message_stop"})); return
        if mode == "bash" and not tu:
            self.wfile.write(ev("content_block_start",{"type":"content_block_start","index":0,"content_block":{"type":"tool_use","id":"toolu_mock1","name":"Bash","input":{}}}))
            self.wfile.write(ev("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"input_json_delta","partial_json":json.dumps({"command":"echo DEBUT-CMD; sleep 40; echo FIN-CMD","description":"test"})}}))
            self.wfile.write(ev("content_block_stop",{"type":"content_block_stop","index":0}))
            self.wfile.write(ev("message_delta",{"type":"message_delta","delta":{"stop_reason":"tool_use","stop_sequence":None},"usage":{"output_tokens":3}}))
            self.wfile.write(ev("message_stop",{"type":"message_stop"})); return
        if mode == "think":
            self.wfile.write(ev("content_block_start",{"type":"content_block_start","index":0,"content_block":{"type":"thinking","thinking":"","signature":""}}))
            self.wfile.write(ev("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"thinking_delta","thinking":"reflexion factice"}}))
            self.wfile.write(ev("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"signature_delta","signature":"c2lnbmF0dXJlLWZhY3RpY2U="}}))
            self.wfile.write(ev("content_block_stop",{"type":"content_block_stop","index":0})); i = 1
        self.wfile.write(ev("content_block_start",{"type":"content_block_start","index":i,"content_block":{"type":"text","text":""}}))
        self.wfile.write(ev("content_block_delta",{"type":"content_block_delta","index":i,"delta":{"type":"text_delta","text":"FIN-DU-MOCK"}}))
        self.wfile.write(ev("content_block_stop",{"type":"content_block_stop","index":i}))
        self.wfile.write(ev("message_delta",{"type":"message_delta","delta":{"stop_reason":"end_turn","stop_sequence":None},"usage":{"output_tokens":3}}))
        self.wfile.write(ev("message_stop",{"type":"message_stop"}))
ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
