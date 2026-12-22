#!/bin/bash
# usage: [MOCKRESP=..] [MOCKSTOP=..] case.sh <version> <cas> ; lance mock.py puis t.py avec le venv v<version>
D=/tmp/veille-work-2026-12-22/py; log=$D/logs/mock-$$.log; : > $log
python3 -I $D/scripts/mock.py 18991 $log & mp=$!; sleep 0.7
timeout 60 env -i PATH=/usr/bin:/bin HOME=$D $D/v$1/bin/python -I $D/scripts/t.py $2 2>&1 | tail -8; echo "py_exit=${PIPESTATUS[0]}"
kill $mp; wait $mp 2>/dev/null; echo "--- requetes:"; cat $log
