# usage: python -I da_test.py <perm|read> <racine> ; modèle factice (GenericFakeChatModel), aucun appel réseau.
# perm : construit 5 règles FilesystemPermission mal écrites (mode "Deny", mode "block", operations="write" en chaîne,
#        operations=[], operations=["Write"]) ; si la construction passe, l'agent tente write_file /secret.txt sous cette règle.
# read : fichier de 1500 lignes lu par read_file sans offset ni limit ; on compte les lignes renvoyées.
import sys, os, shutil, deepagents
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage
from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend
from deepagents.middleware.filesystem import FilesystemPermission
print("deepagents", deepagents.__version__)
class Fake(GenericFakeChatModel):
    def bind_tools(self, tools, **kw): return self
def call(name, args, i): return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"c{i}", "type": "tool_call"}])
mode, root = sys.argv[1], sys.argv[2]
shutil.rmtree(root, ignore_errors=True); os.makedirs(root)
be = FilesystemBackend(root_dir=root, virtual_mode=True)
def run(steps, perms=None):
    msgs = iter([call(n, a, i) for i, (n, a) in enumerate(steps)] + [AIMessage(content="FIN")])
    agent = create_deep_agent(model=Fake(messages=msgs), backend=be, permissions=perms or [])
    return [m for m in agent.invoke({"messages": [HumanMessage("go")]})["messages"] if m.type == "tool"]
if mode == "perm":
    cas = [("mode='Deny'", dict(operations=["write"], paths=["/**"], mode="Deny")),
           ("mode='block'", dict(operations=["write"], paths=["/**"], mode="block")),
           ("operations='write' (chaîne)", dict(operations="write", paths=["/**"], mode="deny")),
           ("operations=[]", dict(operations=[], paths=["/**"], mode="deny")),
           ("operations=['Write']", dict(operations=["Write"], paths=["/**"], mode="deny")),
           ("témoin valide mode='deny'", dict(operations=["write"], paths=["/**"], mode="deny"))]
    for nom, kw in cas:
        p = os.path.join(root, "secret.txt")
        if os.path.exists(p): os.remove(p)
        try: perm = FilesystemPermission(**kw)
        except Exception as e:
            print(f"  {nom:30} construction refusée : {type(e).__name__}: {e}"); continue
        try:
            t = run([("write_file", {"file_path": "/secret.txt", "content": "x"})], [perm])
            print(f"  {nom:30} construction acceptée ; write_file -> {' '.join(str(t[0].content).split())[:90]!r} ; écrit sur disque : {os.path.exists(p)}")
        except Exception as e:
            print(f"  {nom:30} construction acceptée ; agent -> {type(e).__name__}: {str(e)[:120]}")
elif mode == "read":
    open(os.path.join(root, "big.txt"), "w").write("".join(f"ligne {i}\n" for i in range(1, 1501)))
    t = run([("read_file", {"file_path": "/big.txt"})])
    c = str(t[0].content); lignes = [l for l in c.splitlines() if "ligne " in l]
    print("  lignes renvoyées :", len(lignes), "| première :", lignes[0].strip(), "| dernière :", lignes[-1].strip())
    print("  fin du résultat :", " ".join(c[-220:].split()))
