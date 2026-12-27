# is_blocked_ip et validate_url du module de sécurité (crewai_tools.security en 1.15.54, crewai_core.security en 1.15.55).
from importlib.metadata import version
try:
    from crewai_core.security.safe_path import is_blocked_ip, validate_url; mod = "crewai_core.security"
except ImportError:
    from crewai_tools.security.safe_path import is_blocked_ip, validate_url; mod = "crewai_tools.security"
print("crewai-core", version("crewai-core"), "| module", mod)
for ip in ["224.0.0.1", "239.255.255.250", "ff02::1", "ff05::2", "::ffff:224.0.0.1", "127.0.0.1", "2002:a9fe:a9fe::", "2001:0:4136:e378:8000:63bf:5601:5601", "8.8.8.8", "2606:4700::1111"]:
    print(f"  {ip:40} {'BLOQUÉ' if is_blocked_ip(ip) else 'autorisé'}")
for u in ["http://127.0.0.1\\@example.com/", "http://8.8.8.8\\@example.com/", "http://8.8.8.8/", "http://224.0.0.1/"]:
    try: validate_url(u); print(f"  validate_url {u!r:36} -> accepté")
    except ValueError as e: print(f"  validate_url {u!r:36} -> ValueError: {str(e)[:110]}")
