# Faux /v1/messages, hors réseau. usage: server.py <port>
# Chemin selon l'en-tête x-cas : "ok" -> JSON complet ; "coupe" -> content-length 400, 20 octets puis fermeture ;
# "coupe-sse" -> SSE message_start + début de texte puis fermeture sans message_stop. Compte les requêtes reçues (GET /count).
import json, sys, socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
st = {"n": 0}
MSG = {"id":"msg_1","type":"message","role":"assistant","model":"claude-opus-4-8","content":[{"type":"text","text":"OK-MOCK"}],"stop_reason":"end_turn","stop_sequence":None,"usage":{"input_tokens":1,"output_tokens":1}}
def ev(t, d): return f"event: {t}\ndata: {json.dumps(d)}\n\n".encode()
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def do_GET(self):
        b = str(st["n"]).encode(); self.send_response(200); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        self.rfile.read(int(self.headers.get("content-length", 0))); st["n"] += 1
        cas = self.headers.get("x-cas", "ok")
        if cas == "ok":
            b = json.dumps(MSG).encode(); self.send_response(200); self.send_header("content-type","application/json"); self.send_header("content-length",str(len(b))); self.end_headers(); self.wfile.write(b); return
        if cas == "coupe":
            self.send_response(200); self.send_header("content-type","application/json"); self.send_header("content-length","400"); self.end_headers()
            self.wfile.write(json.dumps(MSG).encode()[:20]); self.wfile.flush()
        else:
            self.send_response(200); self.send_header("content-type","text/event-stream"); self.send_header("transfer-encoding","chunked"); self.end_headers()
            for chunk in [ev("message_start",{"type":"message_start","message":{**MSG,"content":[],"stop_reason":None}}),
                          ev("content_block_start",{"type":"content_block_start","index":0,"content_block":{"type":"text","text":""}}),
                          ev("content_block_delta",{"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"DEBUT"}})]:
                self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
            self.wfile.flush()
        self.connection.shutdown(socket.SHUT_RDWR); self.connection.close(); self.close_connection = True
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
