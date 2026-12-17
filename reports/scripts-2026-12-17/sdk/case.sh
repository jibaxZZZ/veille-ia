#!/bin/bash
# usage: MODE=abort|copy|mcp case.sh <version_sdk> ; HOME et projet isolés, faux endpoint sur 18991, wrapper qui consigne chaque lancement de claude. DELAY=<ms> : attente avant de modifier les options (mode copy).
D=/tmp/veille-work-2026-12-17/sdk; v=$1; log=$D/logs/mock-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H $P
python3 -I $D/scripts/mock_api.py 18991 $log & mp=$!; sleep 1
timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18991 MODE=$MODE DELAY=$DELAY WRAP=$D/scripts/wrap.sh \
  WRAPLOG=$D/logs/wrap-$v-$$.log REAL=$D/v$v/node_modules/@anthropic-ai/claude-agent-sdk-linux-x64/claude \
  node $D/scripts/opts.mjs $D/v$v $P 2>&1 | cut -c1-400
echo "node_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null; rm -rf $H
