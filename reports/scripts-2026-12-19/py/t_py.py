# usage: python -I t_py.py <dossier_de_travail> ; MODE=files|mw
# files : outils fichiers de beta_agent_toolset_20260401 face aux liens symboliques et caractères de contrôle.
# mw    : middleware qui met un en-tête à None, contre un faux /v1/messages local (consigne les en-têtes x-test reçus).
import os, sys, json, stat, asyncio, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import anthropic
base = sys.argv[1]; mode = os.environ["MODE"]
print("anthropic", anthropic.__version__)
if mode == "files":
    from anthropic.lib.tools.agent_toolset import AgentToolContext, beta_agent_toolset_20260401
    wd = os.path.join(base, "wd"); out = os.path.join(base, "dehors"); os.makedirs(wd); os.makedirs(out)
    open(os.path.join(wd, "vrai.txt"), "w").write("CONTENU-INTERNE\n"); open(os.path.join(out, "secret.txt"), "w").write("CONTENU-EXTERNE\n")
    os.symlink(os.path.join(wd, "vrai.txt"), os.path.join(wd, "lien_abs_interne"))   # lien absolu vers un fichier DANS workdir
    os.symlink("vrai.txt", os.path.join(wd, "lien_rel"))                              # lien relatif dans workdir
    os.symlink(os.path.join(out, "secret.txt"), os.path.join(wd, "lien_abs_externe")) # lien absolu vers l'extérieur
    os.symlink("../dehors/secret.txt", os.path.join(wd, "lien_rel_externe"))          # lien relatif qui sort
    tools = {t.name: t for t in beta_agent_toolset_20260401(AgentToolContext(workdir=wd))}
    async def call(name, inp):
        try: r = await tools[name].call(inp); return "OK " + repr(r)[:110]
        except Exception as e: return f"REFUS {type(e).__name__}: {str(e)[:110]}"
    async def main():
        for p in ["vrai.txt", "lien_rel", "lien_abs_interne", "lien_abs_externe", "lien_rel_externe"]:
            print(f"read {p}: {await call('read', {'file_path': p})}")
        print(f"write a\\u202eb.txt: {await call('write', {'file_path': 'a\u202eb.txt', 'content': 'x'})}")
        print(f"write a\\x07b.txt: {await call('write', {'file_path': 'a\x07b.txt', 'content': 'x'})}")
        print(f"write lien_abs_interne: {await call('write', {'file_path': 'lien_abs_interne', 'content': 'ECRASE'})}")
        print(f"  vrai.txt après: {open(os.path.join(wd,'vrai.txt')).read().strip()!r}")
        os.umask(0o022)
        print(f"write nouveau.txt: {await call('write', {'file_path': 'nouveau.txt', 'content': 'n'})}")
        print(f"  mode de nouveau.txt: {oct(stat.S_IMODE(os.stat(os.path.join(wd,'nouveau.txt')).st_mode))} (umask 022)")
        print(f"write sousdos/n2.txt: {await call('write', {'file_path': 'sousdos/n2.txt', 'content': 'n'})}")
        if os.path.isdir(os.path.join(wd,'sousdos')): print(f"  mode de sousdos/: {oct(stat.S_IMODE(os.stat(os.path.join(wd,'sousdos')).st_mode))}")
        print(f"glob **/*.txt: {await call('glob', {'pattern': '**/*.txt'})}")
        print("fichiers de wd:", sorted(os.listdir(wd)))
    asyncio.run(main())
if mode == "mw":
    seen = []
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            self.rfile.read(int(self.headers.get("content-length", 0)))
            seen.append({k: v for k, v in self.headers.items() if k.lower().startswith("x-test")})
            b = json.dumps({"id": "msg_1", "type": "message", "role": "assistant", "model": "m", "content": [{"type": "text", "text": "ok"}], "stop_reason": "end_turn", "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}).encode()
            self.send_response(200); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    class Mw(anthropic.Middleware if hasattr(anthropic, "Middleware") else object):
        def __init__(self, val): self.val = val
        def handle(self, request, call_next):
            return call_next(request.copy(headers={"X-Test-A": "garde", "X-Test-B": self.val}))
    for val in [None, "valeur"]:
        c = anthropic.Anthropic(api_key="fausse-cle-test", base_url=f"http://127.0.0.1:{srv.server_port}", max_retries=0, middleware=[Mw(val)])
        n0 = len(seen)
        try:
            r = c.messages.create(model="m", max_tokens=5, messages=[{"role": "user", "content": "x"}])
            print(f"X-Test-B={val!r}: OK texte={r.content[0].text!r} requêtes={len(seen)-n0} en-têtes reçus={seen[-1] if len(seen)>n0 else None}")
        except Exception as e:
            print(f"X-Test-B={val!r}: LEVE {type(e).__name__}: {str(e)[:160]} requêtes={len(seen)-n0}")
