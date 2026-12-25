# usage: python -I search.py <defaut|visible|none> — search_text transmis au checkpointer pour chaque entrée de transcript
import sys, warnings
from typing import Annotated, TypedDict
from importlib.metadata import version
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.channels.transcript import TranscriptChannel
from langgraph.checkpoint.serde.types import _TranscriptWrite
warnings.simplefilter("ignore")
seen = []
class Rec(InMemorySaver):  # enregistre les entrées de transcript que le canal remet au saver
    def put(self, config, checkpoint, metadata, new_versions):
        for v in checkpoint["channel_values"].values():
            if isinstance(v, _TranscriptWrite):
                seen.extend((type(e.value).__name__, getattr(e, "search_text", "<champ absent>")) for e in v.entries)
        return super().put(config, checkpoint, metadata, new_versions)
mode = sys.argv[1]
def visible(m):  # seulement ce que l'utilisateur voit, en majuscules pour le repérer
    return m.text.upper() if isinstance(m, (HumanMessage, AIMessage)) and not m.additional_kwargs.get("hidden") else None
try:
    ch = {"defaut": lambda: TranscriptChannel(list), "visible": lambda: TranscriptChannel(list, search_text=visible),
          "none": lambda: TranscriptChannel(list, search_text=None)}[mode]()
except TypeError as e:
    print(f"langgraph {version('langgraph')} search={mode}: LEVE TypeError: {e}"); sys.exit(0)
class S(TypedDict):
    messages: Annotated[list, ch]
def node(s):
    return {"messages": [AIMessage("", tool_calls=[{"name": "f", "args": {}, "id": "c1"}]),
                         ToolMessage("sortie outil", tool_call_id="c1"),
                         AIMessage("note interne", additional_kwargs={"hidden": True}),
                         AIMessage("voici la réponse")]}
g = StateGraph(S); g.add_node("n", node); g.add_edge(START, "n"); g.add_edge("n", END)
app = g.compile(checkpointer=Rec())
app.invoke({"messages": [SystemMessage("système"), HumanMessage("bonjour")]}, {"configurable": {"thread_id": "t"}})
print(f"langgraph {version('langgraph')} / checkpoint {version('langgraph-checkpoint')} search={mode}:")
for t, s in seen: print(f"   {t:14} search_text={s!r}")
