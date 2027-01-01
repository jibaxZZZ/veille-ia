"""agno : approbation rejetée puis continue_run avec confirmed=True côté client.
Faux serveur OpenAI local (chat.completions) : 1er appel -> tool_call drop_table, ensuite texte.
Usage : python -I appr.py <cas>   cas = req | runobj | strip | runid | approved
"""
import json, os, sys, tempfile, threading, importlib.metadata as m
from http.server import BaseHTTPRequestHandler, HTTPServer

for k in [k for k in os.environ if k.startswith(("OPENAI_", "AGNO_"))]:
    os.environ.pop(k)  # retirées sans être lues
os.environ["AGNO_TELEMETRY"] = "false"

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        last = body["messages"][-1]
        if last["role"] == "tool":
            msg = {"role": "assistant", "content": "fini"}
        else:
            msg = {"role": "assistant", "content": None, "tool_calls": [{"id": "call_1", "type": "function",
                   "function": {"name": "drop_table", "arguments": json.dumps({"name": "clients"})}}]}
        out = {"id": "x", "object": "chat.completion", "created": 0, "model": "fake",
               "choices": [{"index": 0, "message": msg, "finish_reason": "tool_calls" if msg.get("tool_calls") else "stop"}],
               "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}
        data = json.dumps(out).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

srv = HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()

from agno.agent import Agent
from agno.approval import approval
from agno.tools import tool
from agno.db.sqlite import SqliteDb
from agno.models.openai import OpenAIChat

tmp = tempfile.mkdtemp(prefix="agno-")
MARK = os.path.join(tmp, "DROPPED")

@approval
@tool()
def drop_table(name: str) -> str:
    """Supprime une table."""
    open(MARK, "w").write(name)
    return f"table {name} supprimée"

case = sys.argv[1]
print("agno", m.version("agno"), "| cas", case)
db = SqliteDb(db_file=os.path.join(tmp, "a.db"))
agent = Agent(model=OpenAIChat(id="fake", base_url=f"http://127.0.0.1:{srv.server_port}/v1", api_key="FAKE-KEY", max_retries=0),
              tools=[drop_table], db=db, telemetry=False)
run = agent.run("supprime la table clients", session_id="s1")
print("statut après run:", run.status, "| en pause:", run.is_paused)
apps, n = db.get_approvals(run_id=run.run_id)
print("approbations:", n, [(a["status"], a.get("approval_type")) for a in apps])
decision = "approved" if case == "approved" else "rejected"
upd = db.update_approval(apps[0]["id"], expected_status="pending", status=decision, resolved_by="admin")
print("décision admin:", upd and upd["status"])

if case in ("req", "approved"):
    for r in run.active_requirements:
        r.confirm()  # le client force confirmed=True
    out = agent.continue_run(run_id=run.run_id, requirements=run.requirements, session_id="s1")
elif case in ("runobj", "strip"):
    for r in run.active_requirements:
        r.confirm()
        if case == "strip" and r.tool_execution is not None:
            r.tool_execution.approval_type = None; r.tool_execution.approval_id = None
    for t in run.tools or []:
        t.confirmed = True
        if case == "strip":  # le client efface aussi le marqueur d'approbation
            t.approval_type = None; t.approval_id = None
    out = agent.continue_run(run_response=run, session_id="s1")
elif case == "runid":
    out = agent.continue_run(run_id=run.run_id, session_id="s1")  # sans décision client
print("statut final:", out.status, "| contenu:", repr(out.content)[:120])
print("outil exécuté:", os.path.exists(MARK))
print("tools:", [(t.tool_name, t.confirmed, (t.result or "")[:60]) for t in out.tools or []])
