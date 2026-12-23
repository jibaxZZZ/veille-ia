#!/bin/bash
# usage: case.sh <version> <args nested.py...> ; lance le serveur de la version, envoie les requêtes, l'arrête
V=$1; shift; PORT=18995
v$V/bin/python -I scripts/server.py $PORT > logs/srv-$V.out 2>&1 & P=$!; sleep 3
v$V/bin/pip show mcp 2>/dev/null | sed -n 2p
python3 -I scripts/nested.py $PORT "$@"; echo "client_exit=$?"
kill $P; wait $P 2>/dev/null; echo "--- stderr serveur (5 dernières lignes):"; tail -5 logs/srv-$V.out | cut -c1-200
