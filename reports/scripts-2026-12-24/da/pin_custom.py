# pinned_skills avec une règle de lecture deny/interrupt sur une skill ; modèle factice qui consigne ce qu'il reçoit
import sys, tempfile, os
from pathlib import Path
import deepagents
from deepagents import create_deep_agent
from deepagents.backends.filesystem import FilesystemBackend
from deepagents.middleware.filesystem import FilesystemPermission
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
mode = sys.argv[1]  # deny | interrupt
seen = []
class Fake(GenericFakeChatModel):
    def bind_tools(self, tools, **kw): return self
    def _generate(self, messages, stop=None, run_manager=None, **kw):
        seen.append(messages)
        return super()._generate(messages, stop=stop, run_manager=run_manager, **kw)
root = Path(tempfile.mkdtemp(prefix="da-", dir=os.getcwd()))
for name in ("public", "secret"):
    d = root / "skills" / name; d.mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: skill {name}\n---\nCORPS-{name.upper()}-42\n")
perms = [FilesystemPermission(operations=["read"], paths=["/skills/secret/**"], mode=mode)]
from deepagents.middleware.skills import SkillsMiddleware
bk = FilesystemBackend(root_dir=str(root), virtual_mode=True)
agent = create_deep_agent(model=Fake(messages=iter([AIMessage(content="ok")])), backend=bk,
                          middleware=[SkillsMiddleware(backend=bk, sources=["/skills/"])], permissions=perms)
out = agent.invoke({"messages": [{"role": "user", "content": "go"}], "pinned_skills": ["public", "secret"]})
print("deepagents", deepagents.__version__, "mode", mode, "| appels modèle:", len(seen))
text = "\n".join(str(m.content) for m in seen[0])
for tag in ("CORPS-PUBLIC-42", "CORPS-SECRET-42"):
    print(f"{tag} envoyé au modèle:", tag in text)
pinned = [m.additional_kwargs.get("skill", {}).get("name") for m in seen[0] if m.additional_kwargs.get("lc_source") == "pinned_skill"]
print("messages pinned_skill:", pinned)
print("'skill secret' (description) dans le prompt système:", "skill secret" in str(seen[0][0].content))
