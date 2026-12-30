# Règles de permission et outil glob de deepagents selon la version de wcmatch ; modèle factice qui appelle les outils
import sys, tempfile, os, importlib.metadata as md
from pathlib import Path
from deepagents import create_deep_agent
from deepagents.backends.filesystem import FilesystemBackend
from deepagents.middleware.filesystem import FilesystemPermission
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
class Fake(GenericFakeChatModel):
    def bind_tools(self, tools, **kw): return self
root = Path(tempfile.mkdtemp(prefix="da-", dir=os.getcwd()))
for p, t in {"secret/a.txt": "SECRET-A", "secret/sub/b.txt": "SECRET-B", "vault/c.txt": "SECRET-C", "src/x/m.py": "M", "src/top.py": "T", ".env": "ENV", "prod.env": "PRODENV"}.items():
    f = root / p; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(t)
perms = [FilesystemPermission(operations=["read"], paths=["/secret/**/"], mode="deny"),
         FilesystemPermission(operations=["read"], paths=["/{vault,other}/**/"], mode="deny")]
calls = [("read_file", {"file_path": "/secret/a.txt"}), ("read_file", {"file_path": "/secret/sub/b.txt"}), ("read_file", {"file_path": "/vault/c.txt"}),
         ("glob", {"pattern": "*.env"}), ("glob", {"pattern": "src/**/"}), ("glob", {"pattern": "src/**"})]
msgs = [AIMessage(content="", tool_calls=[{"name": n, "args": a, "id": f"c{i}"}]) for i, (n, a) in enumerate(calls)] + [AIMessage(content="fin")]
agent = create_deep_agent(model=Fake(messages=iter(msgs)), backend=FilesystemBackend(root_dir=str(root), virtual_mode=True), permissions=perms)
out = agent.invoke({"messages": [{"role": "user", "content": "go"}]}, {"recursion_limit": 50})
print("deepagents", md.version("deepagents"), "wcmatch", md.version("wcmatch"))
tm = [m for m in out["messages"] if m.type == "tool"]
for (n, a), m in zip(calls, tm):
    print(f"{n}({list(a.values())[0]}) -> {' '.join(str(m.content).split())[:110]}")
