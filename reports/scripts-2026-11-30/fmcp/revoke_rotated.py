# OAuthProxy : révoquer un refresh token DÉJÀ TOURNÉ doit mettre fin au grant (#6840).
# Faux IdP amont local (127.0.0.1), routes /token et /revoke réelles via ASGI, sans réseau externe.
import asyncio, json, sys, time, logging, threading, fastmcp
import httpx2 as httpx  # fastmcp 4.2.x dépend de httpx2
from http.server import BaseHTTPRequestHandler, HTTPServer
from starlette.applications import Starlette
from fastmcp.server.auth.oauth_proxy import OAuthProxy
from fastmcp.server.auth.oauth_proxy.models import ClientCode
from fastmcp.server.auth.providers.jwt import StaticTokenVerifier
from mcp.server.auth.provider import AuthorizationCode
from mcp.shared.auth import OAuthClientInformationFull
logging.disable(logging.CRITICAL)
UP = []  # appels reçus par le faux IdP
class IdP(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("content-length", 0))).decode()
        UP.append((self.path, body.split("&")[0][:40]))
        out = {"access_token": "upstream-at2", "refresh_token": "upstream-rt2", "expires_in": 3600, "token_type": "Bearer"} if self.path == "/token" else {}
        b = json.dumps(out).encode(); self.send_response(200); self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
srv = HTTPServer(("127.0.0.1", 0), IdP); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
print("fastmcp", fastmcp.__version__)
async def main():
    p = OAuthProxy(upstream_authorization_endpoint=f"http://127.0.0.1:{port}/auth", upstream_token_endpoint=f"http://127.0.0.1:{port}/token",
        upstream_revocation_endpoint=f"http://127.0.0.1:{port}/revoke",
        upstream_client_id="cid", upstream_client_secret="faux-secret-test",
        token_verifier=StaticTokenVerifier(tokens={t: {"client_id": "u", "scopes": ["read"]} for t in ("upstream-at", "upstream-at2")}),
        base_url="http://127.0.0.1:8000", jwt_signing_key="cle-jwt-factice-de-test-0123456789", require_authorization_consent=False)
    app = Starlette(routes=p.get_routes())
    client = OAuthClientInformationFull(client_id="client-1", redirect_uris=["http://127.0.0.1:5555/cb"], token_endpoint_auth_method="client_secret_post", client_secret="secret-client-factice",
                                        grant_types=["authorization_code", "refresh_token"], scope="read")
    await p.register_client(client)
    now = time.time()
    await p._code_store.put(key="CODE1", value=ClientCode(code="CODE1", client_id="client-1", redirect_uri="http://127.0.0.1:5555/cb",
        code_challenge=None, code_challenge_method="S256", scopes=["read"],
        idp_tokens={"access_token": "upstream-at", "refresh_token": "upstream-rt", "expires_in": 3600, "token_type": "Bearer"},
        expires_at=now + 300, created_at=now), ttl=300)
    ac = AuthorizationCode(code="CODE1", scopes=["read"], expires_at=now + 300, client_id="client-1", code_challenge="x",
        redirect_uri="http://127.0.0.1:5555/cb", redirect_uri_provided_explicitly=True)
    t1 = await p.exchange_authorization_code(client, ac)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1:8000") as h:
        r = await h.post("/token", data={"grant_type": "refresh_token", "refresh_token": t1.refresh_token, "client_id": "client-1", "client_secret": "secret-client-factice"})
        print("1. refresh RT1 -> HTTP", r.status_code); t2 = r.json()
        at2, rt2 = t2.get("access_token"), t2.get("refresh_token")
        print("2. AT2 valide avant révocation :", (await p.load_access_token(at2)) is not None)
        r = await h.post("/token", data={"grant_type": "refresh_token", "refresh_token": t1.refresh_token, "client_id": "client-1", "client_secret": "secret-client-factice"})
        print("3. RT1 (tourné) réutilisé pour /token -> HTTP", r.status_code, r.json().get("error"))
        r = await h.post("/revoke", data={"token": t1.refresh_token, "token_type_hint": "refresh_token", "client_id": "client-1", "client_secret": "secret-client-factice"})
        print("4. /revoke RT1 (tourné) -> HTTP", r.status_code, r.text[:150])
        print("5. AT2 valide après révocation de RT1 :", (await p.load_access_token(at2)) is not None)
        r = await h.post("/token", data={"grant_type": "refresh_token", "refresh_token": rt2, "client_id": "client-1", "client_secret": "secret-client-factice"})
        print("6. refresh RT2 après révocation -> HTTP", r.status_code, r.json().get("error", "jetons émis"))
    print("appels faux IdP :", [u[0] for u in UP])
asyncio.run(main())
