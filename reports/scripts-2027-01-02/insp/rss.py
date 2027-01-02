# usage: rss.py <commande...> : lance la commande, relaie sa sortie, affiche maxrss_kb (pic mémoire des enfants) et rend son code de sortie.
import sys, subprocess, resource
rc = subprocess.call(sys.argv[1:])
print(f"maxrss_kb={resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss}", file=sys.stderr)
sys.exit(rc)
