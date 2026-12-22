#!/bin/bash
# usage: [MOCKMODE=text|refusal|so|bash] [MOCKCMD="<cmd>"] [XENV="VAR=val ..."] case.sh <version> <args claude...>
# MOCKIN/MOCKOUT : jetons d entrée/sortie annoncés par le faux serveur (calcul du coût).
# Faux /v1/messages sur 18990, HOME et projet jetables (f.txt de test), env -i : aucune variable du parent, fausse clé.
D=/tmp/veille-work-2026-12-22/cc; v=$1; shift; log=$D/logs/mock-$v-$$.log; : > $log
H=$D/home-$$; P=$D/proj/p-$$; mkdir -p $H $P
printf '# commentaire\nligne-A\n\n   \nligne-B\n#autre\nligne-C\n' > $P/f.txt
MOCKIN="$MOCKIN" MOCKOUT="$MOCKOUT" MOCKMODE="$MOCKMODE" MOCKCMD="$MOCKCMD" python3 -I $D/scripts/mock_api.py 18990 $log & mp=$!; sleep 1
cd $P; timeout 120 env -i ${XENV} PATH=/opt/node22/bin:/usr/bin:/bin HOME=$H ANTHROPIC_BASE_URL=http://127.0.0.1:18990 ANTHROPIC_API_KEY=fausse-cle-test \
  CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 CLAUDE_CODE_MAX_RETRIES=0 \
  $D/v$v/node_modules/.bin/claude "$@" < /dev/null 2>&1 | python3 -I $D/scripts/resume.py
echo "cli_exit=${PIPESTATUS[0]}"; kill $mp; wait $mp 2>/dev/null
echo "--- requetes faux serveur:"; cat $log; rm -rf $H $P
