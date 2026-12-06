# Faux /v1/messages hors réseau. usage: drop_server.py <port> <log>
# Chemin /<mode>/v1/messages ; mode "dropfalse" : en-têtes 200 + content-length 500 + x-should-retry: false,
# puis 20 octets et fermeture (corps coupé). mode "drop" : idem sans x-should-retry.
# Chaque requête est consignée (une ligne).
import sys, socket, threading
port, logp = int(sys.argv[1]), sys.argv[2]
s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("127.0.0.1", port)); s.listen(16)
def handle(c):
    data = b""
    while b"\r\n\r\n" not in data:
        d = c.recv(65536)
        if not d: return c.close()
        data += d
    head, _, body = data.partition(b"\r\n\r\n")
    path = head.split(b" ")[1].decode()
    mode = path.split("/")[1]
    cl = [int(l.split(b":")[1]) for l in head.split(b"\r\n") if l.lower().startswith(b"content-length")]
    while cl and len(body) < cl[0]: body += c.recv(65536)
    open(logp, "a").write(f"requete {path}\n")
    hdr = b"HTTP/1.1 200 OK\r\ncontent-type: application/json\r\ncontent-length: 500\r\n"
    if mode == "dropfalse": hdr += b"x-should-retry: false\r\n"
    c.sendall(hdr + b"\r\n" + b'{"id":"msg_coupe","ty'); c.shutdown(socket.SHUT_RDWR); c.close()
while True:
    c, _ = s.accept(); threading.Thread(target=handle, args=(c,), daemon=True).start()
