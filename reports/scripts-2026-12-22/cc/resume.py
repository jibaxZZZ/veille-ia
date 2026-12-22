# Résume la sortie JSON de claude -p : garde type, subtype, is_error, stop_reason, result, structured_output, modelUsage (clés).
import json, sys
for line in sys.stdin:
    line=line.rstrip("\n")
    try: d=json.loads(line)
    except Exception: print(line[:400]); continue
    if not isinstance(d, dict): print(line[:400]); continue
    print(json.dumps({k: (list(d[k].keys()) if k=="modelUsage" else d.get(k)) for k in ["type","subtype","is_error","stop_reason","terminal_reason","result","structured_output","errors","total_cost_usd","modelUsage"] if k in d}, ensure_ascii=False)[:600])
