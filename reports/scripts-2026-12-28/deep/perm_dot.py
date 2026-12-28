# deepagents : règle deny read "/*.env" (sans **) face à /.env et /prod.env ; modèle factice
import tempfile, os, importlib.metadata as md
from pathlib import Path
import deepagents
from deepagents import create_deep_agent
from deepagents.backends.filesystem import FilesystemBackend
from deepagents.middleware.filesystem import FilesystemPermission
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, ToolMessage
print("deepagents", deepagents.__version__, "| wcmatch", md.version("wcmatch"))
root = Path(tempfile.mkdtemp(prefix="dp-", dir=os.getcwd()))
for p in [".env", "prod.env"]:
    (root / p).write_text(f"SECRET-FACTICE:{p}\n")
class Fake(GenericFakeChatModel):
    def bind_tools(self, tools, **kw): return self
for rule in ["/*.env", "/**/*.env"]:
    calls = [("read_file", {"file_path": "/.env"}), ("read_file", {"file_path": "/prod.env"}), ("grep", {"pattern": "SECRET", "path": "/"})]
    msgs = [AIMessage(content="", tool_calls=[{"name": n, "args": a, "id": f"c{i}"}]) for i, (n, a) in enumerate(calls)] + [AIMessage(content="fin")]
    bk = FilesystemBackend(root_dir=str(root), virtual_mode=True)
    agent = create_deep_agent(model=Fake(messages=iter(msgs)), backend=bk,
                              permissions=[FilesystemPermission(operations=["read"], paths=[rule], mode="deny")])
    out = agent.invoke({"messages": [{"role": "user", "content": "go"}]})
    res = {m.tool_call_id: m.content for m in out["messages"] if isinstance(m, ToolMessage)}
    for i, (n, a) in enumerate(calls):
        print(f"deny {rule!r:12} {n} {list(a.values())[0]!r:12} -> {' '.join(str(res.get(f'c{i}')).split())[:100]}")
