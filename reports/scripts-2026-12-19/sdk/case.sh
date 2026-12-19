#!/bin/bash
# T=t2.mjs pour MODE=sys|resolve. MOCKSYS=1 : le faux serveur consigne system.
# usage: MODE=result|sess|mcp [MOCKFINAL=multi|think] case.sh <version_sdk> ; HOME et projet isolés, faux endpoint sur 18991.
D=/tmp/veille-work-2026-12-19/sdk; v=$1; log=$D/logs/mock-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H $P
MOCKSYS=$MOCKSYS MOCKFINAL=$MOCKFINAL python3 -I $D/scripts/mock_api.py 18991 $log & mp=$!; sleep 1
timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18991 MODE=$MODE \
  node $D/scripts/${T:-t.mjs} $D/v$v $P 2>&1 | cut -c1-400
echo "node_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null; rm -rf $H
