"""usage: python cases.py <port> <reqs.jsonl> ; système blanc et arguments d'outil doublement encodés via litellm.completion vers le faux serveur."""
import sys, json, importlib.metadata as md, litellm
port, reqs = sys.argv[1], sys.argv[2]
kw = dict(model="anthropic/claude-opus-5-6", api_base=f"http://127.0.0.1:{port}", api_key="fake-key", max_tokens=100)
def last():
    return [json.loads(l) for l in open(reqs)][-1]
def run(label, msgs, show):
    try:
        litellm.completion(messages=msgs, **kw); res = "200"
    except Exception as e:
        res = f"{type(e).__name__}: {str(e)[-90:]}"
    print(f"{label} -> {res} | envoyé: {show(last())}")
print("litellm", md.version("litellm"))
u = {"role": "user", "content": "salut"}
sysshow = lambda b: repr(b.get("system", "<absent>"))
run("1 system ' '", [{"role": "system", "content": " "}, u], sysshow)
run("2 system '\\n\\t'", [{"role": "system", "content": "\n\t"}, u], sysshow)
run("3 system liste [' ', 'Règle A']", [{"role": "system", "content": [{"type": "text", "text": " "}, {"type": "text", "text": "Règle A"}]}, u], sysshow)
run("4 system '  Réel  '", [{"role": "system", "content": "  Réel  "}, u], sysshow)
run("5 system ' ' + cache_control", [{"role": "system", "content": [{"type": "text", "text": " ", "cache_control": {"type": "ephemeral"}}]}, u], sysshow)
def tool(args):
    return [{"role": "user", "content": "météo ?"},
            {"role": "assistant", "content": None, "tool_calls": [{"id": "toolu_1", "type": "function", "function": {"name": "meteo", "arguments": args}}]},
            {"role": "tool", "tool_call_id": "toolu_1", "content": "12 °C"}]
tshow = lambda b: repr([c["input"] for m in b["messages"] for c in (m["content"] if isinstance(m["content"], list) else []) if c.get("type") == "tool_use"])
run("6 args simples", tool(json.dumps({"ville": "Paris"})), tshow)
run("7 args doublement encodés", tool(json.dumps(json.dumps({"ville": "Paris"}))), tshow)
run("8 args triplement encodés", tool(json.dumps(json.dumps(json.dumps({"ville": "Paris"})))), tshow)
run("9 args = chaîne JSON d'une liste", tool(json.dumps(json.dumps([1, 2]))), tshow)
run("10 args = chaîne simple", tool(json.dumps("Paris")), tshow)
