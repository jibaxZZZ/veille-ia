#!/bin/bash
# usage: [MODE=image|pdf|texte] case.sh <version_sdk> ; HOME et projet isolés, faux endpoint sur 18991.
D=/tmp/veille-work-2026-12-16/sdk; v=$1; log=$D/logs/mock-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H $P
MOCKUSER=1 python3 -I $D/scripts/mock_api.py 18991 $log & mp=$!; sleep 1
timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18991 MODE=$MODE \
  node $D/scripts/att.mjs $D/v$v $P 2>&1 | cut -c1-600
echo "node_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
echo "--- requetes faux serveur:"; cat $log; rm -rf $H
