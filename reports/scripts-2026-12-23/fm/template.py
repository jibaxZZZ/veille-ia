# Modèle x://{a*}/{b*}/{a*} : temps de match sur une URI longue qui ne correspond pas
import sys, time, fastmcp
from fastmcp.resources.template import match_uri_template
print("fastmcp", fastmcp.__version__)
T = "x://{a*}/{b*}/{a*}"
print("court qui correspond:", match_uri_template("x://p/q/p", T))
for n in [int(a) for a in sys.argv[1:]]:
    uri = "x://" + "/".join(["s"] * n) + "/!"   # segments répétés, pas de correspondance attendue
    t = time.perf_counter(); r = match_uri_template(uri, T); dt = time.perf_counter() - t
    print(f"longueur={len(uri)} résultat={r} durée={dt:.3f}s")
