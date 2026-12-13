# Faux endpoint Anthropic/Bedrock (local, sans réseau). usage: python3 -I mock.py <port> <fichier_entetes>
import json, sys, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
PORT=int(sys.argv[1]); HDR=sys.argv[2]
TEXTS={"m-list":"[]","m-zero":"0","m-false":"false","m-one":"1","m-full":"[1,2]"}
def msg(text):
    return {"id":"msg_mock","type":"message","role":"assistant","model":"mock","content":[{"type":"text","text":text}],
            "stop_reason":"end_turn","stop_sequence":None,"usage":{"input_tokens":1,"output_tokens":1}}
class H(BaseHTTPRequestHandler):
    protocol_version="HTTP/1.1"
    def log_message(self,*a): pass
    def do_POST(self):
        body=json.loads(self.rfile.read(int(self.headers.get("content-length",0))) or b"{}")
        if self.path.startswith("/model/"):
            with open(HDR,"a") as f: f.write(json.dumps({k:v for k,v in self.headers.items() if k.lower() in("authorization","x-amz-security-token","x-amz-date")})+"\n")
            out=json.dumps(msg("ok")).encode()
        elif body.get("stream"):
            self.send_response(200); self.send_header("content-type","text/event-stream"); self.send_header("connection","close"); self.end_headers()
            m=msg(""); m["content"]=[]
            self.wfile.write(b"event: message_start\ndata: "+json.dumps({"type":"message_start","message":m}).encode()+b"\n\n"); self.wfile.flush()
            print(f"[mock] {time.strftime('%T')} flux ouvert, puis silence", flush=True)
            try:
                while True:
                    time.sleep(1)
                    self.wfile.write(b"") ; self.wfile.flush()
                    if self.rfile.peek(1)==b"" if hasattr(self.rfile,'peek') else False: break
            except Exception: pass
            return
        else:
            out=json.dumps(msg(TEXTS.get(body.get("model"),"?"))).encode()
        self.send_response(200); self.send_header("content-type","application/json"); self.send_header("content-length",str(len(out))); self.end_headers(); self.wfile.write(out)
ThreadingHTTPServer.daemon_threads=True
ThreadingHTTPServer(("127.0.0.1",PORT),H).serve_forever()
