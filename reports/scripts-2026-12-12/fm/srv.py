# usage: python srv.py <host> <port> ; serveur FastMCP minimal (outil ping) lancé par run(transport="http").
# GUARD=false|true|auto -> host_origin_protection ; ALLOWED=a,b -> allowed_hosts ; APP=1 -> uvicorn sur http_app() au lieu de run().
import os, sys
from fastmcp import FastMCP
mcp = FastMCP("veille")
@mcp.tool
def ping() -> str: return "pong"
host, port = sys.argv[1], int(sys.argv[2]); kw = {}
g = os.environ.get("GUARD")
if g: kw["host_origin_protection"] = {"false": False, "true": True}.get(g, g)
if os.environ.get("ALLOWED"): kw["allowed_hosts"] = os.environ["ALLOWED"].split(",")
if os.environ.get("APP"):
    import uvicorn; uvicorn.run(mcp.http_app(), host=host, port=port, log_level="warning")
else:
    mcp.run(transport="http", host=host, port=port, show_banner=False, log_level="WARNING", **kw)
