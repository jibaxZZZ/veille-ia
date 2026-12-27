# Outil MCP sans argument chargé par langchain-mcp-adapters : t.args et appel.
import asyncio, sys, langchain_core
from langchain_mcp_adapters.client import MultiServerMCPClient
async def main():
    c = MultiServerMCPClient({"p": {"command": sys.executable, "args": ["-I", "/tmp/veille-work-2026-12-27/lcc/scripts/mcp_noargs.py"], "transport": "stdio"}})
    tools = await c.get_tools(); t = tools[0]
    print("langchain-core", langchain_core.__version__, "| outil", t.name, "| args_schema", t.args_schema)
    try: print("args ->", t.args)
    except Exception as e: print("args ->", type(e).__name__, e)
    print("ainvoke ->", await t.ainvoke({}))
asyncio.run(main())
