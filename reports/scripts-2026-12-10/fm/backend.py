# Backend MCP HTTP sur 127.0.0.1:<port> ; l'outil whoami renvoie l'en-tête Authorization reçu (ou ABSENT).
import sys
from fastmcp import FastMCP
from fastmcp.server.dependencies import get_http_headers
mcp = FastMCP("backend")
@mcp.tool
def whoami() -> str:
    return get_http_headers(include_all=True).get("authorization", "ABSENT")
mcp.run(transport="http", host="127.0.0.1", port=int(sys.argv[1]), show_banner=False, log_level="error")
