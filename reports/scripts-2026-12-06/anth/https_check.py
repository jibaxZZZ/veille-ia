# Appelle la garde interne _require_https (anthropic.lib.credentials._constants), utilisée pour l'URL du token endpoint.
# Fonction privée : test unitaire de la garde, pas du flux d'échange de jetons complet.
import anthropic
from anthropic.lib.credentials._constants import _require_https
urls = ["https://api.example.com", "http://localhost:8080", "http://127.0.0.1:9", "http://[::1]:9",
        "http://localhost.example.com", "http://localhost@example.com", "http://127.0.0.1.nip.io",
        "http://user:motdepasse-factice@example.com"]
print("anthropic", anthropic.__version__)
for u in urls:
    try: _require_https(u, field="base_url"); print(f"ACCEPTE  {u}")
    except Exception as e: print(f"REFUSE   {u}  -> {str(e)[:110]}")
