# A/B : enveloppes héritées lc=1 dans une ligne "json" de checkpoint, avec ou sans allowed_json_modules.
import json, warnings, importlib.metadata as md
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
print("langgraph-checkpoint", md.version("langgraph-checkpoint"), "/ langchain-core", md.version("langchain-core"))
env = {
 "AgentAction (alias hérité)": {"lc":1,"type":"constructor","id":["langchain","schema","agent","AgentAction"],"kwargs":{"tool":"rm","tool_input":"-rf /","log":"x"}},
 "PromptTemplate": {"lc":1,"type":"constructor","id":["langchain","prompts","prompt","PromptTemplate"],"kwargs":{"template":"{x}","input_variables":["x"]}},
 "HumanMessage (type sûr)": {"lc":1,"type":"constructor","id":["langchain","schema","messages","HumanMessage"],"kwargs":{"content":"salut"}},
}
cfgs = {"sans allowlist": None, "allowlist AgentAction": [("langchain_core","agents","AgentAction")]}
for cn, al in cfgs.items():
    s = JsonPlusSerializer(allowed_json_modules=al) if al else JsonPlusSerializer()
    for n, e in env.items():
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            try:
                o = s.loads_typed(("json", json.dumps(e).encode()))
                r = f"{type(o).__module__}.{type(o).__name__}"
            except Exception as ex:
                r = f"EXCEPTION {type(ex).__name__}: {str(ex)[:120]}"
        ws = "; ".join(str(x.message)[:150] for x in w) or "aucun"
        print(f"[{cn}] {n} -> {r} | avertissements: {ws}")
