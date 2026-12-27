#!/bin/bash
# usage: fileurl.sh <1.15.54|1.15.55> : lance le serveur local puis FileUrl dans plusieurs configurations d'environnement.
cd /tmp/veille-work-2026-12-27/crew; v=$1; P=18$((RANDOM%900+100))
python3 -I scripts/srv.py $P 2> logs/srv-$v.log & S=$!; sleep 1
E="env -i PATH=/usr/bin:/bin HOME=/tmp/veille-work-2026-12-27/crew"
echo "## sans variable"; $E v$v/bin/python -I scripts/fileurl.py $P 2>&1 | grep -v Warning
echo "## liste blanche localhost"; $E CREWAI_TOOLS_ALLOWED_PRIVATE_HOSTS=localhost v$v/bin/python -I scripts/fileurl.py $P 2>&1 | grep -v Warning
echo "## échappatoire ALLOW_UNSAFE_PATHS=true"; $E CREWAI_TOOLS_ALLOW_UNSAFE_PATHS=true v$v/bin/python -I scripts/fileurl.py $P 2>&1 | grep -v Warning | grep -v "^WARNING\|skipping"
echo "## échappatoire + FORCE_SAFE_PATHS=true"; $E CREWAI_TOOLS_ALLOW_UNSAFE_PATHS=true CREWAI_TOOLS_FORCE_SAFE_PATHS=true v$v/bin/python -I scripts/fileurl.py $P 2>&1 | grep -v Warning | grep -v "^WARNING\|skipping"
kill $S; echo "## requêtes reçues par le serveur :"; sort logs/srv-$v.log | uniq -c
