#!/bin/bash
# usage: MODE=... ctrl.sh <version_sdk> ; CLI Claude Code 2.1.346 pour les deux versions du SDK, faux /v1/messages port 18998.
D=/tmp/veille-work-2026-12-12/sdk; s=$1; log=$D/logs/mock-$s-$MODE-$$.log; : > $log; H=$D/home-$$; mkdir -p $H
python3 -I $D/scripts/mock_tool.py 18998 $log >/dev/null 2>&1 & mp=$!; sleep 1
cd $D; timeout 90 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H MODE=$MODE ANTHROPIC_BASE_URL=http://127.0.0.1:18998 \
  node scripts/ctrl.mjs $D/v$s $D/proj /tmp/veille-work-2026-12-12/cc/v2.1.346/node_modules/.bin/claude 2>&1 | cut -c1-260 | head -15
echo "node_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null; echo "--- requetes faux serveur:"; cat $log; rm -rf $H
