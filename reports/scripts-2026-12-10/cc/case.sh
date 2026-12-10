#!/bin/bash
# usage: [HMODE=ok|fail|badjson|slow] [USERSETTINGS='<json>'] [ENVX='VAR=val'] case.sh <version> <args claude...>
# Faux /v1/messages sur 18991 qui consigne les en-têtes x-gw*. HOME et projet isolés.
D=/tmp/veille-work-2026-12-10/cc; v=$1; shift; log=$D/logs/mock-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H/.claude $P
[ -n "$USERSETTINGS" ] && echo "$USERSETTINGS" > $H/.claude/settings.json
# PROJSETTINGS : écrit dans <projet>/.claude/settings.json (espace de travail jamais approuvé)
[ -n "$PROJSETTINGS" ] && { mkdir -p $P/.claude; echo "$PROJSETTINGS" > $P/.claude/settings.json; }
# TRUST=1 : marque le projet comme approuvé dans ~/.claude.json (hasTrustDialogAccepted)
[ -n "$TRUST" ] && echo "{\"projects\":{\"$P\":{\"hasTrustDialogAccepted\":true}}}" > $H/.claude.json
python3 -I $D/scripts/mock_hdr.py 18991 $log & mp=$!; sleep 1
cd $P; timeout 120 env -i PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H HMODE="$HMODE" ANTHROPIC_BASE_URL=http://127.0.0.1:18991 ANTHROPIC_API_KEY=fausse-cle-test \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 CLAUDE_CODE_MAX_RETRIES=0 $ENVX \
  $D/v$v/node_modules/.bin/claude "$@" < /dev/null 2>&1 | cut -c1-300
echo "cli_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
echo "appels helper: $(cat $H/helper-calls 2>/dev/null || echo 0)"
echo "--- requetes faux serveur:"; cat $log; rm -rf $H
