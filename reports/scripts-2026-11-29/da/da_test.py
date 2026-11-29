# usage: python -I da_test.py <perm|memory> <racine> ; modèle factice (GenericFakeChatModel), aucun appel réseau.
# perm   : FilesystemBackend(virtual_mode=True) sur <racine> contenant .env, config/.npmrc, config/app.toml, notes/.hidden/k.txt
#          règle : deny read sur /** sauf allow read sur /notes/*.md (déclarée avant) ; l'agent lit les fichiers puis ls / glob
# memory : AGENTS.md avec un commentaire HTML hors code, un dans un bloc ``` et un dans un `span` ; on capture le prompt système vu par le modèle
import sys, deepagents
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from deepagents.middleware.filesystem import FilesystemPermission
print("deepagents", deepagents.__version__)
SEEN = []
class Fake(GenericFakeChatModel):
    def bind_tools(self, tools, **kw): return self
    def _generate(self, messages, *a, **kw):
        SEEN.append(messages); return super()._generate(messages, *a, **kw)
def call(name, args, i): return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"c{i}", "type": "tool_call"}])
mode, root = sys.argv[1], sys.argv[2]
be = FilesystemBackend(root_dir=root, virtual_mode=True)
if mode == "perm":
    perms = [FilesystemPermission(operations=["read"], paths=["/notes/*.md"], mode="allow"),
             FilesystemPermission(operations=["read", "write"], paths=["/**"], mode="deny")]
    steps = [("read_file", {"file_path": "/notes/a.md"}), ("read_file", {"file_path": "/config/app.toml"}),
             ("read_file", {"file_path": "/.env"}), ("read_file", {"file_path": "/config/.npmrc"}),
             ("read_file", {"file_path": "/notes/.hidden/k.txt"}), ("write_file", {"file_path": "/.bashrc", "content": "echo pwn"}),
             ("ls", {"path": "/config"}), ("glob", {"pattern": "**/.*", "path": "/"})]
    msgs = iter([call(n, a, i) for i, (n, a) in enumerate(steps)] + [AIMessage(content="FIN")])
    agent = create_deep_agent(model=Fake(messages=msgs), backend=be, permissions=perms)
    r = agent.invoke({"messages": [HumanMessage("lis")]})
    calls = {m.tool_calls[0]["id"]: m.tool_calls[0] for m in r["messages"] if getattr(m, "tool_calls", None)}
    for m in r["messages"]:
        if m.type == "tool":
            a = calls[m.tool_call_id]["args"]
            print(f"  {m.name}({a.get('file_path') or a.get('pattern') or a.get('path')}):", " ".join(str(m.content).split())[:150])
    import os; print("  /.bashrc écrit sur disque :", os.path.exists(os.path.join(root, ".bashrc")))
elif mode == "memory":
    agent = create_deep_agent(model=Fake(messages=iter([AIMessage(content="FIN")])), backend=be, memory=["/AGENTS.md"])
    agent.invoke({"messages": [HumanMessage("salut")]})
    sysmsg = str(SEEN[0][0].content)
    for marq in ("NOTE-AUTEUR-HORS-CODE", "<!-- DANS-BLOC -->", "`<!-- DANS-SPAN -->`"):
        print(f"  {marq!r:28} présent dans le prompt système : {marq in sysmsg}")
    i = sysmsg.find("Règle 1"); print("  extrait :", ascii(sysmsg[i:i+200]))
