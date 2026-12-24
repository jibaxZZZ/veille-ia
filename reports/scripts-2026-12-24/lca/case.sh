#!/bin/bash
# usage: case.sh <version> <mode serveur> <cas client>
v=$1; mode=$2; cas=$3; log=logs/req-$v-$mode-$cas.jsonl; rm -f $log
python3 -I scripts/mock_api.py 18992 $mode $log & pid=$!; sleep 1
timeout 60 v$v/bin/python -I scripts/client.py $cas 2>&1 | grep -v -i warning | head -25; echo "client_exit=${PIPESTATUS[0]}"
kill $pid; echo "requêtes: $(wc -l < $log) ; 1re: $(head -1 $log | cut -c1-200)"
