# usage: python3 -I check_hdr.py <fichier_entetes> — compare la génération de l'AccessKeyId et celle du jeton de session de chaque requête
import json,sys,re
ok=mix=0
for l in open(sys.argv[1]):
    h={k.lower():v for k,v in json.loads(l).items()}
    ak=re.search(r"Credential=AKIAFAUXGEN(\d+)/",h["authorization"]).group(1); tk=h["x-amz-security-token"][-3:]
    same= ak==tk; ok+=same; mix+=not same
    print(f"AccessKeyId gen{ak}  jeton gen{tk}  {'cohérent' if same else 'MÉLANGÉ'}")
print(f"cohérentes={ok} mélangées={mix}")
