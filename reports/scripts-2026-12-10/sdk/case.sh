#!/bin/bash
# usage: BAD=<variante> case.sh <version> ; faux endpoint sur 18992, HOME et projet isolés.
D=/tmp/veille-work-2026-12-10/sdk; v=$1; log=$D/logs/mock-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H $P
python3 -I $D/scripts/mock_hdr.py 18992 $log & mp=$!; sleep 1
timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H BAD="$BAD" ANTHROPIC_BASE_URL=http://127.0.0.1:18992 node $D/scripts/agents.mjs $D/v$v $P 2>&1
echo "node_exit=$?"; kill $mp; wait $mp 2>/dev/null; echo "requetes: $(wc -l < $log)"; rm -rf $H
