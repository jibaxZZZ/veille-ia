#!/bin/bash
# usage: [IN=<texte sur stdin>] [T=<délai s>] [P=<chemin mode edit>] case.sh <version> <mode> <args claude...> ; faux serveur sur 18941 puis claude sous env -i
D=/tmp/veille-work-2026-12-01/cc; v=$1; mode=$2; shift 2; log=$D/logs/mock-$v-$mode.log; : > $log
python3 -I $D/scripts/mock_api.py 18941 $log $mode "$P" & mp=$!; sleep 1
mkdir -p $D/home-$v $D/proj
cd $D/proj && env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$D/home-$v ANTHROPIC_BASE_URL=http://127.0.0.1:18941 ANTHROPIC_API_KEY=fausse-cle-test \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout ${T:-120} $D/v$v/node_modules/.bin/claude "$@" < <(printf "%s" "${IN:-}"); echo "cli_exit=$?"
kill $mp; echo "--- requêtes au faux serveur :"; sed 's/^/  /' $log
