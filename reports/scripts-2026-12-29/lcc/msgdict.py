# convert_to_messages sur des dicts issus de model_dump() (PR #42696) + reducer LangGraph add_messages
import importlib.metadata as md
from langchain_core.messages import AIMessage, ToolMessage, HumanMessage, convert_to_messages
print("langchain-core", md.version("langchain-core"), "langgraph", md.version("langgraph"))
m = AIMessage("ok", id="a1", usage_metadata={"input_tokens": 1, "output_tokens": 2, "total_tokens": 3},
              invalid_tool_calls=[{"name": "f", "args": "{bad", "id": "t9", "error": "json", "type": "invalid_tool_call"}])
r = convert_to_messages([m.model_dump()])[0]
print("1 usage_metadata:", r.usage_metadata)
print("1 invalid_tool_calls:", [c["id"] for c in r.invalid_tool_calls])
print("1 additional_kwargs keys:", sorted(r.additional_kwargs))
print("1 round-trip égal:", r == m)
t = ToolMessage("res", tool_call_id="t1", artifact={"k": 1}, status="error")
rt = convert_to_messages([t.model_dump()])[0]
print("2 ToolMessage artifact/status:", rt.artifact, rt.status)
h = HumanMessage("hi", name="bob", id="h1"); rh = convert_to_messages([h.model_dump()])[0]
print("3 Human name/id:", rh.name, rh.id)
# cas limite : clé inconnue -> additional_kwargs
rc = convert_to_messages([{"role": "assistant", "content": "x", "foo": 1}])[0]
print("4 clé inconnue foo ->", rc.additional_kwargs)
# cas limite : usage_metadata partiel
try:
    rp = convert_to_messages([{"type": "ai", "content": "x", "usage_metadata": {"total_tokens": 3}}])[0]
    print("5 usage partiel ->", rp.usage_metadata, "| additional_kwargs", rp.additional_kwargs)
except Exception as e:
    print("5 usage partiel ->", type(e).__name__, str(e).splitlines()[0])
# cas limite : ancien format additional_kwargs.usage_metadata
rl = convert_to_messages([{"type": "ai", "content": "x", "additional_kwargs": {"usage_metadata": {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}}}])[0]
print("6 legacy additional_kwargs.usage_metadata -> usage_metadata:", rl.usage_metadata, "| additional_kwargs:", rl.additional_kwargs)
# LangGraph : reducer add_messages avec un dict model_dump()
from langgraph.graph.message import add_messages
merged = add_messages([HumanMessage("q", id="h0")], [m.model_dump()])
print("7 add_messages usage_metadata:", merged[-1].usage_metadata)
