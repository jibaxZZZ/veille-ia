# usage: check_bytes.py <fichier de sortie brute>
# Compte les caractères de contrôle C1 bruts (U+0080-U+009F) et ESC bruts (0x1B) dans la sortie,
# puis vérifie que le JSON (s'il y en a) se reparse vers la même chaîne que celle envoyée par le serveur.
import sys, json
raw = open(sys.argv[1], "rb").read().decode("utf-8", "replace")
c1 = sum(1 for ch in raw if 0x80 <= ord(ch) <= 0x9F)
esc = raw.count("\x1b")
print(f"octets={len(raw.encode())} C1_bruts={c1} ESC_bruts={esc}")
print("echappements \\u009b/\\u009d presents:", "\\u009b" in raw.lower(), "\\u009d" in raw.lower())
HOSTILE = "debut\u009b31mROUGE\u009d0;TITRE-PIEGE\u0007\u001b[32mVERT fin"
try:
    i = raw.index("{"); obj = json.loads(raw[i:raw.rindex("}") + 1])
    found = (obj.get("content", [{}])[0].get("text") == HOSTILE) if isinstance(obj, dict) and "content" in obj else None
    print("JSON reparse OK ; texte identique a l'original:", found)
except Exception as e:
    print("JSON reparse:", type(e).__name__, str(e)[:120])
