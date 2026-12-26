#!/bin/bash
# usage: ui.sh <venv> <port> ; compte les fichiers de l'UI admin dans le paquet, lance le proxy et interroge /ui
V=$1; P=$2; D=/tmp/veille-work-2026-12-26/llm
OUT=$($D/$V/bin/python -I -c "import litellm,os;print(os.path.join(os.path.dirname(litellm.__file__),'proxy','_experimental','out'))")
echo "$V : fichiers sous proxy/_experimental/out = $(find $OUT -type f 2>/dev/null | wc -l), index.html = $([ -f $OUT/index.html ] && echo oui || echo non)"
cd $D && LITELLM_TELEMETRY=False DISABLE_SCHEMA_UPDATE=True $D/$V/bin/litellm --config cfg.yaml --port $P > proxy-$V.log 2>&1 &
PID=$!
for i in $(seq 60); do curl -s -o /dev/null http://127.0.0.1:$P/health/liveliness && break; sleep 1; done
echo "$V : GET /ui → $(curl -s -o /dev/null -w '%{http_code}' -L http://127.0.0.1:$P/ui) ; GET /ui/ → $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:$P/ui/) ; /health/liveliness → $(curl -s http://127.0.0.1:$P/health/liveliness)"
kill $PID; wait $PID 2>/dev/null
