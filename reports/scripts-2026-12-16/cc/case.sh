#!/bin/bash
# usage: [MOCKCMD="<cmd>"] [MOCKUSER=1] [CMDFILE=<fichier .md>] case.sh <version> <args claude...>
# Faux /v1/messages sur 18981, HOME et projet isolés (a.txt). CMDFILE copié en .claude/commands/prix.md du projet.
# Affiche ensuite le contenu du HOME et du projet, puis le journal du faux serveur.
D=/tmp/veille-work-2026-12-16/cc; v=$1; shift; log=$D/logs/mock-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H/garde $P; echo contenu > $P/a.txt; echo temoin > $H/garde/temoin.txt
if [ -n "$CMDFILE" ]; then mkdir -p $P/.claude/commands; cp "$CMDFILE" $P/.claude/commands/$(basename $CMDFILE); fi
MOCKCMD="$MOCKCMD" MOCKUSER="$MOCKUSER" python3 -I $D/scripts/mock_api.py 18981 $log & mp=$!; sleep 1
cd $P; timeout 120 env -i ${XENV} PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18981 ANTHROPIC_API_KEY=fausse-cle-test \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 CLAUDE_CODE_MAX_RETRIES=0 \
  $D/v$v/node_modules/.bin/claude "$@" < ${STDINFILE:-/dev/null} 2>&1 | cut -c1-300
echo "cli_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
echo "HOME existe: $([ -d $H ] && echo oui || echo NON) | temoin: $(cat $H/garde/temoin.txt 2>/dev/null || echo ABSENT)"
echo "fichiers projet: $(cd $P && ls | tr '\n' ' ')"
echo "--- requetes faux serveur:"; cat $log; rm -rf $H
