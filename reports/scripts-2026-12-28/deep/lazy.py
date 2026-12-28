# deepagents : modules fournisseurs chargés après import + création d'un agent (modèle factice), langchain-openai installé
import sys, time
t = time.perf_counter()
import deepagents
from deepagents import create_deep_agent
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
class Fake(GenericFakeChatModel):
    def bind_tools(self, tools, **kw): return self
a = create_deep_agent(model=Fake(messages=iter([AIMessage(content="ok")])))
a.invoke({"messages": [{"role": "user", "content": "go"}]})
print("deepagents", deepagents.__version__, f"| import+agent+invoke {time.perf_counter()-t:.2f}s")
for m in ["openai", "langchain_openai", "anthropic", "langchain_anthropic", "boto3", "langchain_fireworks"]:
    print(f"  {m:20} chargé : {m in sys.modules}")
