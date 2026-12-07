# Faux /v1/messages en SSE, hors réseau. usage: sse_server.py <port>
# Le mode est le 1er segment du chemin de base : /stall/v1/messages, /pings/..., /slowopen/..., /ok/...
#  stall    : message_start puis plus rien pendant 20 s, puis fin normale
#  pings    : message_start, puis un événement "ping" toutes les 1 s pendant 6 s, puis le texte et la fin
#  slowopen : attend 8 s avant d'envoyer les en-têtes HTTP, puis réponse normale
#  ok       : réponse normale immédiate
import json, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
def ev(t, d): return f"event: {t}\ndata: {json.dumps(d)}\n\n".encode()
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        mode = self.path.strip("/").split("/")[0]
        n = int(self.headers.get("content-length", 0)); body = json.loads(self.rfile.read(n) or b"{}")
        sys.stderr.write(f"POST {self.path} mode={mode} stream={body.get('stream')}\n"); sys.stderr.flush()
        if mode == "slowopen": time.sleep(8)
        msg = {"id":"msg_mock","type":"message","role":"assistant","model":body.get("model"),"content":[],"stop_reason":None,"stop_sequence":None,"usage":{"input_tokens":5,"output_tokens":1}}
        self.send_response(200); self.send_header("content-type","text/event-stream"); self.end_headers()
        try:
            self.wfile.write(ev("message_start",{"type":"message_start","message":msg})); self.wfile.flush()
            if mode == "stall": time.sleep(20)
            if mode == "pings":
                for _ in range(6): time.sleep(1); self.wfile.write(ev("ping",{"type":"ping"})); self.wfile.flush()
            self.wfile.write(ev("content_block_start",{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}))
            self.wfile.write(ev("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"FIN-DU-MOCK"}}))
            self.wfile.write(ev("content_block_stop",{"type":"content_block_stop","index":0}))
            self.wfile.write(ev("message_delta",{"type":"message_delta","delta":{"stop_reason":"end_turn","stop_sequence":None},"usage":{"output_tokens":3}}))
            self.wfile.write(ev("message_stop",{"type":"message_stop"}))
        except (BrokenPipeError, ConnectionResetError): sys.stderr.write("client parti\n")
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
