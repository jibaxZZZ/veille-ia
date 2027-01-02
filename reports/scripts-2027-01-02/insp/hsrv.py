# Serveur MCP Streamable HTTP minimal (stdlib). Outil "big" : renvoie un texte de <mb> Mo.
# Modes (argv[2]) : json (réponse JSON), gzip (JSON compressé gzip), sse (un événement SSE), err (HTTP 500 avec corps de <mb> Mo)
import sys, json, gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
PORT, MODE = int(sys.argv[1]), sys.argv[2]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(405); self.send_header("Allow", "POST"); self.end_headers()
    def do_DELETE(self):
        self.send_response(200); self.end_headers()
    def do_POST(self):
        msg = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if "id" not in msg:
            self.send_response(202); self.end_headers(); return
        m = msg["method"]
        if m == "initialize":
            res = {"protocolVersion": msg["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "big", "version": "0"}}
        elif m == "tools/list":
            res = {"tools": [{"name": "big", "description": "texte de mb Mo", "inputSchema": {"type": "object", "properties": {"mb": {"type": "number"}}}}]}
        elif m == "tools/call":
            mb = msg["params"]["arguments"].get("mb", 1)
            n = int(mb * 1024 * 1024)
            sys.stderr.write(f"tools/call mb={mb} mode={MODE}\n"); sys.stderr.flush()
            if MODE == "err":
                body = b"E" * n
                self.send_response(500); self.send_header("Content-Type", "text/plain"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body); return
            res = {"content": [{"type": "text", "text": "A" * n}]}
        else:
            res = {}
        body = json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": res}).encode()
        self.send_response(200)
        if MODE == "sse" and m == "tools/call":
            body = b"event: message\ndata: " + body + b"\n\n"
            self.send_header("Content-Type", "text/event-stream")
        else:
            self.send_header("Content-Type", "application/json")
        if MODE == "gzip" and m == "tools/call":
            body = gzip.compress(body); self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
