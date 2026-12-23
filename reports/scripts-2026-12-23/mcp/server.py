# Serveur MCPServer en Streamable HTTP (json_response) ; outil profondeur(x) rend la profondeur d'imbrication reçue
import sys, mcp, uvicorn
from mcp.server.mcpserver import MCPServer
s = MCPServer("t")
def depth(o):
    d = 0
    while isinstance(o, (list, dict)) and o:
        o = o[0] if isinstance(o, list) else next(iter(o.values())); d += 1
    return d
@s.tool()
def profondeur(x: list) -> str:
    return f"profondeur reçue={depth(x)}"
@s.tool()
def journal(n: int) -> str:
    import logging; logging.getLogger("mcp.test").warning("X" * n); return "ok"
app = s.streamable_http_app(json_response=True, stateless_http=True)
uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
