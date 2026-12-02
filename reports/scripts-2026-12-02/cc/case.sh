#!/bin/bash
# usage: [T=<délai s>] [E="VAR=val ..."] case.sh <version> <mode> <args claude...> ; faux serveur sur 18942 puis claude sous env -i
D=/tmp/veille-work-2026-12-02/cc; v=$1; mode=$2; shift 2; log=$D/logs/mock-$v-$mode.log; : > $log
python3 -I $D/scripts/mock_api.py 18942 $log $mode & mp=$!; sleep 1
mkdir -p $D/home-$v $D/proj
cd $D/proj && env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$D/home-$v ANTHROPIC_BASE_URL=http://127.0.0.1:18942 ANTHROPIC_API_KEY=fausse-cle-test \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 CLAUDE_CODE_MAX_RETRIES=0 $E timeout ${T:-120} $D/v$v/node_modules/.bin/claude "$@" < /dev/null 2>&1 | tail -15; echo "cli_exit=${PIPESTATUS[0]}"
kill $mp; echo "--- requêtes au faux serveur :"; sed 's/^/  /' $log
