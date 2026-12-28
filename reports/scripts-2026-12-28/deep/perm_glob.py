# deepagents : glob et FilesystemPermission après passage de wcmatch 11 -> 13 ; modèle factice qui émet des appels d'outils
import sys, tempfile, os, importlib.metadata as md
from pathlib import Path
import deepagents
from deepagents import create_deep_agent
from deepagents.backends.filesystem import FilesystemBackend
from deepagents.middleware.filesystem import FilesystemPermission
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, ToolMessage
print("deepagents", deepagents.__version__, "| wcmatch", md.version("wcmatch"))
root = Path(tempfile.mkdtemp(prefix="da-", dir=os.getcwd()))
for p in [".env", "prod.env", "secret/a.txt", "secret/sub/b.txt", ".github/workflows/ci.yml", "app/.venv/pyvenv.cfg", "pub.txt"]:
    f = root / p; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(f"CONTENU:{p}\n")
calls = [("glob", {"pattern": "*.env"}), ("glob", {"pattern": "*.venv/pyvenv.cfg"}), ("glob", {"pattern": "*.yml"}),
         ("read_file", {"file_path": "/.env"}), ("read_file", {"file_path": "/prod.env"}),
         ("read_file", {"file_path": "/secret/sub/b.txt"}), ("read_file", {"file_path": "/secret/a.txt"}),
         ("read_file", {"file_path": "/pub.txt"})]
msgs = [AIMessage(content="", tool_calls=[{"name": n, "args": a, "id": f"c{i}"}]) for i, (n, a) in enumerate(calls)] + [AIMessage(content="fin")]
class Fake(GenericFakeChatModel):
    def bind_tools(self, tools, **kw): return self
perms = [FilesystemPermission(operations=["read"], paths=["/**/*.env"], mode="deny"),
         FilesystemPermission(operations=["read"], paths=["/secret/**/"], mode="deny")]
bk = FilesystemBackend(root_dir=str(root), virtual_mode=True)
agent = create_deep_agent(model=Fake(messages=iter(msgs)), backend=bk, permissions=perms)
out = agent.invoke({"messages": [{"role": "user", "content": "go"}]}, {"recursion_limit": 60})
res = {m.tool_call_id: m.content for m in out["messages"] if isinstance(m, ToolMessage)}
for i, (n, a) in enumerate(calls):
    txt = " ".join(str(res.get(f"c{i}", "<pas de réponse>")).split())
    print(f"{n} {list(a.values())[0]!r:26} -> {txt[:110]}")
# cas limite : expansion d'accolades au-delà de 1000 alternatives (2^11 = 2048)
try:
    big = FilesystemPermission(operations=["read"], paths=["/" + "{a,b}" * 11 + "/**"], mode="deny")
    a2 = create_deep_agent(model=Fake(messages=iter([AIMessage(content="", tool_calls=[{"name": "read_file", "args": {"file_path": "/pub.txt"}, "id": "z"}]), AIMessage(content="fin")])), backend=bk, permissions=[big])
    o2 = a2.invoke({"messages": [{"role": "user", "content": "go"}]})
    print("accolades 2048 alternatives -> read /pub.txt :", " ".join(str([m.content for m in o2["messages"] if isinstance(m, ToolMessage)]).split())[:140])
except Exception as e:
    print("accolades 2048 alternatives -> exception", type(e).__name__, str(e)[:140])
