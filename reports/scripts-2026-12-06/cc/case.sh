#!/bin/bash
# usage: case.sh <version> <args claude...> ; faux /v1/messages (mode ok) sur 18961, HOME isolé.
# Affiche : sortie claude (stdout+stderr), cli_exit, nombre de requêtes reçues par le faux serveur.
D=/tmp/veille-work-2026-12-06/cc; v=$1; shift; log=$D/logs/mock-$$.log; : > $log
H=$D/home-$v-$$; mkdir -p $H
python3 -I $D/scripts/mock_api.py 18961 $log ok & mp=$!; sleep 1
cd $D/proj
timeout 60 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18961 ANTHROPIC_API_KEY=fausse-cle-test \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 CLAUDE_CODE_MAX_RETRIES=0 \
  $D/v$v/node_modules/.bin/claude "$@" < <(printf "%s" "${IN:-}") 2>&1 | cut -c1-300
echo "cli_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
echo "requetes_faux_serveur=$(grep -c POST $log)"; rm -rf $H
