# Proxy MCP HTTP sur 127.0.0.1:<port> vers le backend.
# AUTH=1 : auth=StaticTokenVerifier (jeton client "jeton-client-factice"). BACKHDR=1 : le transport backend porte
# son propre en-tête Authorization "Bearer jeton-backend-factice".
import sys, os
from fastmcp.server import create_proxy
from fastmcp.client.transports import StreamableHttpTransport
from fastmcp.server.auth.providers.jwt import StaticTokenVerifier
port, back = int(sys.argv[1]), sys.argv[2]
target = StreamableHttpTransport(back, headers={"Authorization": "Bearer jeton-backend-factice"}) if os.environ.get("BACKHDR") else back
kw = {}
if os.environ.get("AUTH"):
    kw["auth"] = StaticTokenVerifier(tokens={"jeton-client-factice": {"client_id": "c1", "scopes": []}})
create_proxy(target, name="proxy", **kw).run(transport="http", host="127.0.0.1", port=port, show_banner=False, log_level="error")
