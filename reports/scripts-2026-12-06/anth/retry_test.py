# usage: retry_test.py <port> <mode> <log> ; un appel messages.create avec max_retries=2, compte les requêtes reçues.
import sys, anthropic
port, mode, logp = sys.argv[1], sys.argv[2], sys.argv[3]
open(logp, "w").close()
c = anthropic.Anthropic(api_key="fausse-cle-test", base_url=f"http://127.0.0.1:{port}/{mode}", max_retries=2, timeout=10)
try:
    c.messages.create(model="claude-test", max_tokens=5, messages=[{"role": "user", "content": "x"}])
    print("pas d'erreur")
except Exception as e:
    print("erreur:", type(e).__name__, "-", str(e)[:200])
print(f"anthropic {anthropic.__version__} mode={mode} requetes_recues={sum(1 for _ in open(logp))}")
