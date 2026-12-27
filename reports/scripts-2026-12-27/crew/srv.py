# Serveur HTTP local : /secret.txt renvoie un canary ; /redir redirige vers http://127.0.0.1:<port>/secret.txt
import http.server, sys
PORT = int(sys.argv[1])
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        sys.stderr.write(f"HIT {self.path}\n"); sys.stderr.flush()
        if self.path == "/redir":
            self.send_response(302); self.send_header("Location", f"http://127.0.0.1:{PORT}/secret.txt"); self.end_headers(); return
        body = b"CANARY-INTERNE-42"
        self.send_response(200); self.send_header("Content-Type", "text/plain"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
http.server.HTTPServer(("127.0.0.1", PORT), H).serve_forever()
