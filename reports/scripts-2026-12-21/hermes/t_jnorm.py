# Cas limites de validation de jitter_seconds.
import sys; sys.path.insert(0, sys.argv[1])
from cron.jobs_time import normalize_jitter_seconds as n
for v in (None, "", 0, "300", 300, 2.5, True, -5, "abc", 10**9):
    try: print(f"{v!r:>12} -> {n(v)!r}")
    except Exception as e: print(f"{v!r:>12} -> {type(e).__name__}: {str(e)[:110]}")
