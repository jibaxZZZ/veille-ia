# Faux /v1/messages JSON (non streamé), hors réseau. usage: mock.py <port> <log>
# Réponse : MOCKRESP=tool -> tool_use add(2,3) ; MOCKRESP=badjson -> texte '{"ok": "pas-un-bool"' ; MOCKRESP=goodjson -> '{"ok": true}'.
# stop_reason = MOCKSTOP (défaut schema_enforcement_failed) au 1er appel, puis texte FIN + end_turn.
import json, sys, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, logp = int(sys.argv[1]), sys.argv[2]; st={"n":0}
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def do_POST(self):
        raw=self.rfile.read(int(self.headers.get("content-length",0))); body=json.loads(raw); st["n"]+=1
        open(logp,"a").write(f"POST n={st['n']} model={body.get('model')} thinking={json.dumps(body.get('thinking'))} output_config={json.dumps(body.get('output_config'))[:120]} anthropic-beta={self.headers.get('anthropic-beta')}\n")
        r=os.environ.get("MOCKRESP","tool")
        if st["n"]==1:
            c={"tool":{"type":"tool_use","id":"toolu_1","name":"add","input":{"a":2,"b":3}},"badjson":{"type":"text","text":'{"ok": "pas-un-bool"'},"goodjson":{"type":"text","text":'{"ok": true}'}}[r]
            stop=os.environ.get("MOCKSTOP","schema_enforcement_failed")
        else: c={"type":"text","text":"FIN"}; stop="end_turn"
        m={"id":f"msg_{st['n']}","type":"message","role":"assistant","model":body.get("model"),"content":[c],"stop_reason":stop,"stop_sequence":None,"usage":{"input_tokens":5,"output_tokens":5}}
        b=json.dumps(m).encode(); self.send_response(200); self.send_header("content-type","application/json"); self.send_header("content-length",str(len(b))); self.end_headers(); self.wfile.write(b)
ThreadingHTTPServer(("127.0.0.1",port),H).serve_forever()
