#!/bin/bash
# usage: MOCKCMD="<cmd>" [CB=allow|deny] [RULE=1] case.sh <version_sdk> ; HOME et projet isolés (a.txt), faux endpoint sur 18991.
D=/tmp/veille-work-2026-12-15/sdk; v=$1; log=$D/logs/mock-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H $P; echo contenu > $P/a.txt; echo accent > "$P/été.txt"
MOCKCMD="$MOCKCMD" python3 -I $D/scripts/mock_api.py 18991 $log & mp=$!; sleep 1
timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18991 ${CB:+CB=$CB} ${RULE:+RULE=$RULE} \
  node $D/scripts/ro.mjs $D/v$v $P 2>&1 | cut -c1-500
echo "node_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
echo "fichiers projet: $(cd $P && ls | tr '\n' ' ')"
echo "--- requetes faux serveur:"; cat $log; rm -rf $H
