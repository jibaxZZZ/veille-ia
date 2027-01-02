#!/bin/bash
# usage: size.sh <v2.21.0|v2.22.0> <mode json|gzip|sse|err> <mb> [options CLI supplémentaires]
# Lance hsrv.py, appelle l'outil big via la CLI, affiche le code de sortie, la taille du texte reçu (ou l'erreur) et le pic mémoire (maxrss) du processus CLI.
cd /tmp/veille-work-2027-01-02/insp
v=$1; mode=$2; mb=$3; shift 3
port=$((19000 + RANDOM % 900))
python3 -I scripts/hsrv.py $port $mode 2>>logs/hsrv.log & sp=$!; sleep 0.7
out=$(python3 -I scripts/rss.py timeout 120 env -i HOME=$PWD PATH=/opt/node22/bin:/usr/bin:/bin $v/node_modules/.bin/mcp-inspector --cli http://127.0.0.1:$port/mcp --transport http --method tools/call --tool-name big --tool-arg mb=$mb --format json "$@" 2>&1); rc=$?
kill $sp 2>/dev/null
echo "== $v mode=$mode mb=$mb $*"
echo "$out" | python3 -I -c '
import sys,re
t=sys.stdin.read()
m=re.search(r"\"text\": ?\"(A+)\"",t)
if m: print("texte reçu:",len(m.group(1)),"octets")
else: print(re.sub(r"(A{40})A+|(E{40})E+",lambda x:(x.group(1) or x.group(2))+"…",t)[-600:])
'
echo "$out" | grep -o 'maxrss_kb=[0-9]*'
echo "cli_exit=$rc"
