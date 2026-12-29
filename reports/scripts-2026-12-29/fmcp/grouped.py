# Annotated[Model, Depends()] (groupe de paramètres) : toujours accepté ?
import asyncio
from typing import Annotated
from pydantic import BaseModel
import fastmcp
from fastapi import Depends
from fastmcp import FastMCP, Client
class Filters(BaseModel):
    q: str = "x"
def search(f: Annotated[Filters, Depends()]) -> str: return f.q
async def main():
    print("fastmcp", fastmcp.__version__)
    mcp = FastMCP("t"); mcp.tool(search)
    async with Client(mcp) as c:
        t = (await c.list_tools())[0]
        print("props", list(t.input_schema.get("properties", {})))
        r = await c.call_tool("search", {"f": {"q": "client"}}, raise_on_error=False)
        print("call ->", r.is_error, r.content[0].text)
asyncio.run(main())
