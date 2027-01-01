"""agno : FallbackConfig(sticky=True, retry_primary_after=...).
Deux faux serveurs OpenAI locaux : le primaire répond toujours 500, le secours répond "ok".
On compte les requêtes reçues par chacun sur 3 runs (+1 après expiration).
Usage : python -I sticky.py <cas>   cas = off | sticky | retry | neg
"""
import json, os, sys, threading, time, importlib.metadata as m
from http.server import BaseHTTPRequestHandler, HTTPServer

for k in [k for k in os.environ if k.startswith(("OPENAI_", "AGNO_"))]:
    os.environ.pop(k)
os.environ["AGNO_TELEMETRY"] = "false"
hits = {"primary": 0, "fallback": 0}

def mk(name, code):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            hits[name] += 1
            if code != 200:
                data = json.dumps({"error": {"message": "boom", "type": "server_error"}}).encode()
            else:
                data = json.dumps({"id": "x", "object": "chat.completion", "created": 0, "model": "fake",
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": f"ok de {name}"}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}).encode()
            self.send_response(code); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    s = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_port

pp, fp = mk("primary", 500), mk("fallback", 200)
from agno.agent import Agent
from agno.models.fallback import FallbackConfig
from agno.models.openai import OpenAIChat

case = sys.argv[1]
print("agno", m.version("agno"), "| cas", case)
prim = OpenAIChat(id="prim", base_url=f"http://127.0.0.1:{pp}/v1", api_key="FAKE", max_retries=0)
fb = OpenAIChat(id="fb", base_url=f"http://127.0.0.1:{fp}/v1", api_key="FAKE", max_retries=0)
kw = {"off": {}, "sticky": {"sticky": True}, "retry": {"sticky": True, "retry_primary_after": 1.0},
      "neg": {"sticky": True, "retry_primary_after": -1}}[case]
try:
    cfg = FallbackConfig(on_error=[fb], **kw)
except Exception as e:
    print("FallbackConfig:", type(e).__name__, str(e)[:150]); sys.exit(0)
agent = Agent(model=prim, fallback_config=cfg, telemetry=False, retries=0)
for i in range(3):
    r = agent.run(f"q{i}")
    print(f"run {i+1}: {r.content!r} | requêtes primaire={hits['primary']} secours={hits['fallback']}")
if case == "retry":
    time.sleep(1.2)
    r = agent.run("q-après-délai")
    print(f"run 4 (après 1,2 s): {r.content!r} | requêtes primaire={hits['primary']} secours={hits['fallback']}")
