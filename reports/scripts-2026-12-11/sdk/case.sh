#!/bin/bash
# usage: DELIV=... case.sh <version_sdk> <version_cli>
D=/tmp/veille-work-2026-12-11/sdk; s=$1; c=$2; log=$D/logs/mock-$s-$$.log; : > $log; A=$D/logs/argv-$$.txt; : > $A
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H $P
python3 -I $D/scripts/mock_tool.py 18993 $log & mp=$!; sleep 1
cd $D; timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H DELIV=$DELIV NODENY=$NODENY ANTHROPIC_BASE_URL=http://127.0.0.1:18993 \
  ARGV_LOG=$A REAL_CLI=/tmp/veille-work-2026-12-11/cc/v$c/node_modules/.bin/claude \
  node scripts/settings.mjs $D/v$s $P $D/scripts/wrap.sh 2>&1 | cut -c1-260
echo "node_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
echo "--- requetes faux serveur:"; cat $log
echo "--- argv CLI: --settings present=$(grep -cx -- '--settings' $A) ; secret factice dans argv=$(grep -c valeur-factice-123 $A) ; options settings: $(grep -E -- '^--(settings|setting-sources|sdk)' $A | tr '\n' ' ')"
rm -rf $H
