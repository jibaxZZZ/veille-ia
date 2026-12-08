# usage: python -I logs_test.py <port> ; logger "anthropic" en DEBUG (sans variable d'env), 1 appel api_key puis 1 appel auth_token.
# Cherche dans le journal capturé les valeurs factices des identifiants.
import io, logging, sys, anthropic
buf = io.StringIO(); h = logging.StreamHandler(buf); h.setLevel(logging.DEBUG)
for name in ("anthropic", "httpx"): lg = logging.getLogger(name); lg.setLevel(logging.DEBUG); lg.addHandler(h)
base = f"http://127.0.0.1:{sys.argv[1]}"
KEY, TOK = "fausse-cle-AAAA1111", "faux-jeton-BBBB2222"
for kw in ({"api_key": KEY}, {"auth_token": TOK}):
    c = anthropic.Anthropic(base_url=base, max_retries=0, **kw)
    r = c.messages.create(model="claude-opus-4-8", max_tokens=5, messages=[{"role":"user","content":"x"}])
    print(list(kw)[0], "->", r.content[0].text)
log = buf.getvalue()
print("anthropic", anthropic.__version__, "| lignes de log:", log.count("\n"))
for s in (KEY, TOK): print(f"{s!r} present dans le log: {s in log} ({log.count(s)} fois)")
for line in log.splitlines():
    if "x-api-key" in line.lower() or "authorization" in line.lower():
        i = max(line.lower().find("x-api-key"), line.lower().find("authorization")); print("extrait:", line[max(0,i-5):i+70])
