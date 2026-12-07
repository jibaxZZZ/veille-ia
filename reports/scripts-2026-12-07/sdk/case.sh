#!/bin/bash
# usage: [OPT_OUT=1] case.sh <version_sdk> <classif:500|ok> ; HOME et projet isolés, faux endpoint sur 18991.
D=/tmp/veille-work-2026-12-07/sdk; v=$1; c=$2; log=$D/logs/mock-$v-$c-$$.log; : > $log
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H $P
python3 -I $D/scripts/mock_api.py 18991 $log $c & mp=$!; sleep 1
timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18991 ${OPT_OUT:+OPT_OUT=$OPT_OUT} \
  node $D/scripts/auto.mjs $D/v$v $P 2>&1 | cut -c1-700
echo "node_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
echo "fichier CREE-PAR-BASH present: $([ -e $P/CREE-PAR-BASH ] && echo oui || echo non)"
echo "--- requetes faux serveur:"; cat $log; rm -rf $H
