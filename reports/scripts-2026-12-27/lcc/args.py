# BaseTool.args sur un args_schema dict sans "properties" (cas d'un outil MCP sans argument).
import langchain_core, traceback
from langchain_core.tools import StructuredTool, tool
from langchain_core.utils.function_calling import convert_to_openai_tool
print("langchain-core", langchain_core.__version__)
def noargs(**kw): return f"ok {kw}"
schemas = {"type-object": {"type": "object"}, "vide": {}, "avec-props": {"type": "object", "properties": {"q": {"type": "string"}}, "required": ["q"]},
           "props-null": {"type": "object", "properties": None}}
for name, sch in schemas.items():
    t = StructuredTool(name="t_" + name.replace("-", "_"), description="outil", args_schema=sch, func=noargs)
    print(f"== {name} {sch}")
    for label, f in [("args", lambda: t.args),
                     ("invoke", lambda: t.invoke({"q": "x"} if name == "avec-props" else {})),
                     ("tool_call_schema", lambda: t.tool_call_schema),
                     ("openai params", lambda: convert_to_openai_tool(t)["function"]["parameters"])]:
        try: print(f"  {label:16} -> {f()!r}")
        except Exception as e: print(f"  {label:16} -> {type(e).__name__}: {e}")
