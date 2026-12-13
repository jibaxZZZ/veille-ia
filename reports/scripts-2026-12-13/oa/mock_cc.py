# Faux endpoint Chat Completions (local). usage: python3 -I mock_cc.py <port>
import json, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
ANSI="Bonjour \x1b]0;titre-pirate\x07\x1b[2J\x1b[31mrouge\x1b[0m \x9b31m fin"
def comp(msg, fr):
    return {"id":"chatcmpl-mock","object":"chat.completion","created":int(time.time()),"model":"mock",
            "choices":[{"index":0,"message":msg,"finish_reason":fr}],"usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}}
TOOLCALL={"role":"assistant","content":None,"tool_calls":[{"id":"call_1","type":"function","function":{"name":"lookup","arguments":"{\"q\": \"ARG-OUTIL-7\"}"}}]}
class H(BaseHTTPRequestHandler):
    protocol_version="HTTP/1.1"
    def log_message(self,*a): pass
    def do_POST(self):
        b=json.loads(self.rfile.read(int(self.headers["content-length"])))
        m=b.get("model"); last=b["messages"][-1]["role"]
        if m=="m-ansi": r=comp({"role":"assistant","content":ANSI},"stop")
        elif m=="m-loop": r=comp(TOOLCALL,"tool_calls")
        elif last=="tool": r=comp({"role":"assistant","content":"réponse finale"},"stop")
        else: r=comp(TOOLCALL,"tool_calls")
        out=json.dumps(r).encode()
        self.send_response(200); self.send_header("content-type","application/json"); self.send_header("content-length",str(len(out))); self.end_headers(); self.wfile.write(out)
ThreadingHTTPServer(("127.0.0.1",int(sys.argv[1])),H).serve_forever()
