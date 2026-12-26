"""usage: python thinking.py <port> <reqs.jsonl> ; tour 1 (réponse thinking/texte/thinking/texte/tool_use) puis tour 2 avec le résultat d'outil, via litellm.completion."""
import sys, json, importlib.metadata as md, litellm
port, reqs = sys.argv[1], sys.argv[2]
open(reqs, "w").close()
kw = dict(model="anthropic/claude-opus-5-6", api_base=f"http://127.0.0.1:{port}", api_key="fake-key", max_tokens=1000,
          thinking={"type": "enabled", "budget_tokens": 500},
          tools=[{"type": "function", "function": {"name": "meteo", "parameters": {"type": "object", "properties": {"ville": {"type": "string"}}}}}])
msgs = [{"role": "user", "content": "météo à Paris ?"}]
r = litellm.completion(messages=msgs, **kw)
m = r.choices[0].message
print("litellm", md.version("litellm"))
print("tour 1 content =", repr(m.content))
print("tour 1 thinking_blocks =", [(b.get("signature"), b.get("text_offset")) for b in (m.thinking_blocks or [])])
msgs += [m.model_dump(exclude_none=True), {"role": "tool", "tool_call_id": m.tool_calls[0].id, "content": "12 °C"}]
r2 = litellm.completion(messages=msgs, **kw)
sent = [json.loads(l) for l in open(reqs)][1]
asst = [x for x in sent["messages"] if x["role"] == "assistant"][0]["content"]
print("tour 2 bloc assistant envoyé à Anthropic =", [(b["type"], b.get("signature") or b.get("text") or b.get("name")) for b in asst])
print("text_offset envoyé en amont :", "text_offset" in json.dumps(sent))
print("tour 2 réponse =", r2.choices[0].message.content)
