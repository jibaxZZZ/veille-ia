# usage: python -I logs_hdr_test.py <port> ; logger "anthropic" en DEBUG (sans variable d'env).
# Identifiants factices passés en en-têtes par requête (extra_headers), comme derrière une passerelle : Authorization, x-api-key, Proxy-Authorization, X-Custom-Token.
import io, logging, sys, anthropic
buf = io.StringIO(); h = logging.StreamHandler(buf); h.setLevel(logging.DEBUG)
lg = logging.getLogger("anthropic"); lg.setLevel(logging.DEBUG); lg.addHandler(h)
c = anthropic.Anthropic(base_url=f"http://127.0.0.1:{sys.argv[1]}", api_key="fausse-cle-client", max_retries=0)
H = {"Authorization": "Bearer faux-AUTH-1111", "x-api-key": "faux-XKEY-2222", "Proxy-Authorization": "Basic faux-PROXY-3333", "X-Custom-Token": "faux-CUSTOM-4444"}
r = c.messages.create(model="claude-opus-4-8", max_tokens=5, messages=[{"role":"user","content":"x"}], extra_headers=H)
log = buf.getvalue()
print("anthropic", anthropic.__version__, "| reponse:", r.content[0].text)
for k, v in H.items(): print(f"{k:20s} valeur en clair dans le log: {v.split()[-1] in log}")
for line in log.splitlines():
    if "Request options" in line: i = line.find("'headers'"); print("extrait:", line[i:i+200])
