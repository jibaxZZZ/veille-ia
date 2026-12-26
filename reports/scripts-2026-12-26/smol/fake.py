"""Modèle factice sans réseau pour CodeAgent : enregistre ce qu'il reçoit."""
from smolagents.models import Model, ChatMessage, MessageRole
SEEN = []
class Fake(Model):
    def generate(self, messages, stop_sequences=None, **kw):
        txt = "\n".join(str(m.content if hasattr(m, "content") else m.get("content")) for m in messages)
        SEEN.append(txt)
        last = str(messages[-1].content if hasattr(messages[-1], "content") else messages[-1]["content"])
        if "SET" in last:
            code = 'secret = "XYZ-SESSION-A"\nfinal_answer("ok")'
        else:
            code = 'try:\n    r = secret\nexcept NameError:\n    r = "ABSENT"\nfinal_answer(r)'
        return ChatMessage(role=MessageRole.ASSISTANT, content=f"Thought: test\n<code>\n{code}\n</code>")
