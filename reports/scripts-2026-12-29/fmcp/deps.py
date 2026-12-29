# FastAPI Depends sur des outils FastMCP : registration et appel client
import asyncio, sys
from typing import Annotated
import fastmcp
from fastapi import Depends
from fastmcp import FastMCP, Client
from fastmcp.dependencies import Depends as MCPDepends

def current_user() -> str:
    return "alice"

CASES = {}
def case(name):
    def deco(fn): CASES[name] = fn; return fn
    return deco

@case("annotated_fastapi_depends")
def whoami(user: Annotated[str, Depends(current_user)]) -> str: return user
@case("default_fastapi_depends")
def whoami2(user: str = Depends(current_user)) -> str: return user
@case("both_markers")
def whoami3(user: Annotated[str, Depends(current_user), MCPDepends(current_user)]) -> str: return user
@case("fastmcp_depends_only")
def whoami4(user: str = MCPDepends(current_user)) -> str: return user
def check(token: str = Depends(current_user)) -> str: return token
@case("nested_factory_default")
def whoami5(user: str = MCPDepends(check)) -> str: return str(user)
class Filters:
    def __init__(self, q: str = "x"): self.q = q
@case("grouped_depends_empty")
def search(f: Annotated[Filters, Depends()]) -> str: return f.q

async def main():
    print("fastmcp", fastmcp.__version__)
    for name, fn in CASES.items():
        mcp = FastMCP("t")
        try:
            mcp.tool(fn)
        except Exception as e:
            print(f"{name:28} REGISTER -> {type(e).__name__}: {str(e)[:160]}")
            continue
        async with Client(mcp) as c:
            tools = await c.list_tools()
            props = list(tools[0].inputSchema.get("properties", {}))
            args = {"user": "admin"} if "user" in props else ({"f": {"q": "evil"}} if "f" in props else {})
            try:
                r = await c.call_tool(tools[0].name, args, raise_on_error=False)
                txt = r.content[0].text if r.content else None
                print(f"{name:28} props={props} call{args} -> is_error={r.is_error} {txt!r:.80}")
            except Exception as e:
                print(f"{name:28} props={props} call{args} -> {type(e).__name__}: {str(e)[:100]}")
asyncio.run(main())
