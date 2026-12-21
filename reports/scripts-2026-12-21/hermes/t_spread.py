# Décalage de démarrage opt-in des tâches planifiées (jitter_seconds) : borne, déterminisme, exclusions.
import sys; sys.path.insert(0, sys.argv[1])  # racine du clone v1.0.8
from cron.occurrences import spread_offset_seconds, spread_holds
from datetime import datetime, timedelta, UTC
def job(**k):
    j = {"id": "veille", "schedule": {"kind": "cron", "expr": "0 2 * * *"}, "next_run_at": "2026-12-22T02:00:00+00:00"}
    j.update(k); return j
slot = "2026-12-22T02:00:00+00:00"
print("sans opt-in (jitter absent):", spread_offset_seconds(job(), slot))
offs = [spread_offset_seconds(job(jitter_seconds=600), slot) for _ in range(3)]
print("jitter 600, 3 appels même slot:", offs)
print("jitter 600, 20 slots:", [spread_offset_seconds(job(jitter_seconds=600), f"2026-12-{d:02d}T02:00:00+00:00") for d in range(1, 21)])
print("jitter 600, 3 autres ids même slot:", [spread_offset_seconds(job(id=i, jitter_seconds=600), slot) for i in ("a", "b", "c")])
big = [spread_offset_seconds(job(id=f"j{i}", jitter_seconds=10**7), slot) for i in range(200)]
print("jitter 10^7 (cron quotidien), max sur 200 ids:", max(big), "(< 86400/2 - 60 ?", max(big) <= 86400 // 2 - 60, ")")
hourly = [spread_offset_seconds(job(id=f"h{i}", schedule={"kind": "cron", "expr": "0 * * * *"}, jitter_seconds=3600), slot) for i in range(200)]
print("cron horaire, jitter 3600, max sur 200 ids:", max(hourly))
print("schedule interval, jitter 600:", spread_offset_seconds(job(schedule={"kind": "interval", "minutes": 30}, jitter_seconds=600), slot))
print("tir manuel (manual_run_at == next_run_at):", spread_offset_seconds(job(jitter_seconds=600, manual_run_at=slot), slot))
j = job(jitter_seconds=600); o = spread_offset_seconds(j, slot); due = datetime.fromisoformat(slot)
print(f"spread_holds à due+0s: {spread_holds(dict(j), due, due)} ; à due+{o}s: {spread_holds(dict(j), due, due + timedelta(seconds=o))} (offset={o})")
