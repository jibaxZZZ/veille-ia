#!/bin/bash
# usage: args.sh <v2.20.0|v2.21.0> : appelle l'outil echo via la CLI avec des arguments typés et affiche ce que le serveur a reçu.
cd /tmp/veille-work-2026-12-27/insp
v=$1; srvlog=logs/srv-$v.log; : > $srvlog
I="timeout 60 env -i HOME=/tmp/veille-work-2026-12-27/insp PATH=/usr/local/bin:/usr/bin:/bin $v/node_modules/.bin/mcp-inspector --cli python3 -I scripts/srv.py $srvlog --method tools/call --tool-name echo --format json"
run() { echo "-- $1"; out=$(eval "$I $1" 2>&1); rc=$?; echo "$out" | grep -o 'RECU [^"]*\(\\"[^"]*\)*' | head -1 | sed 's/\\"/"/g'; [ $rc -ne 0 ] && echo "$out" | tail -3; echo "cli_exit=$rc"; }
echo "== $($v/node_modules/.bin/mcp-inspector --version 2>&1 | tail -1)"
run "--tool-args-json '{\"count\":\"01\",\"enabled\":\"yes\"}'"
run "--tool-args-json '{\"count\":\"abc\"}'"
run "--tool-args-json '{\"count\":\"9007199254740993\"}'"
run "--tool-args-json '{\"count\":7,\"enabled\":true,\"limit\":null}'"
run "--tool-arg limit=abc"
run "--tool-arg limit=01"
run "--tool-arg limit=0.5"
run "--tool-arg count=abc"
run "--tool-arg count=12 enabled=true name=007"
echo "-- reçu par le serveur (journal) :"; cat $srvlog
