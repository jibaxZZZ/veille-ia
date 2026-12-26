"""usage: python offset_edge.py <port> <reqs.jsonl> ; cas limite : le client raccourcit content (2 car.) alors que text_offset vaut 9."""
import sys, json, importlib.metadata as md, litellm
port, reqs = sys.argv[1], sys.argv[2]
open(reqs, "w").close()
kw = dict(model="anthropic/claude-opus-5-6", api_base=f"http://127.0.0.1:{port}", api_key="fake-key", max_tokens=1000,
          thinking={"type": "enabled", "budget_tokens": 500},
          tools=[{"type": "function", "function": {"name": "meteo", "parameters": {"type": "object", "properties": {"ville": {"type": "string"}}}}}])
msgs = [{"role": "user", "content": "météo à Paris ?"}]
m = litellm.completion(messages=msgs, **kw).choices[0].message
d = m.model_dump(exclude_none=True); d["content"] = "OK"
msgs += [d, {"role": "tool", "tool_call_id": m.tool_calls[0].id, "content": "12 °C"}]
try:
    litellm.completion(messages=msgs, **kw)
    sent = [json.loads(l) for l in open(reqs)][1]
    asst = [x for x in sent["messages"] if x["role"] == "assistant"][0]["content"]
    print(md.version("litellm"), "content raccourci → envoyé :", [(b["type"], b.get("signature") or b.get("text") or b.get("name")) for b in asst])
except Exception as e:
    print(md.version("litellm"), "content raccourci →", type(e).__name__, str(e)[:200])
